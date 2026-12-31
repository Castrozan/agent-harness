#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define ACKNOWLEDGEMENT_TIMEOUT_MILLISECONDS 100
#define SERVER_START_RETRY_SECONDS 30
#define READ_BYTES 65536

extern char **environ;

struct buffer {
  char *bytes;
  size_t length;
  size_t capacity;
};

static int append(struct buffer *buffer, const void *bytes, size_t length) {
  if (buffer->length + length > buffer->capacity) {
    size_t capacity = (buffer->length + length) * 2 + READ_BYTES;
    char *grown = realloc(buffer->bytes, capacity);
    if (grown == NULL) return 0;
    buffer->bytes = grown;
    buffer->capacity = capacity;
  }
  memcpy(buffer->bytes + buffer->length, bytes, length);
  buffer->length += length;
  return 1;
}

static int append_text(struct buffer *buffer, const char *text) {
  return append(buffer, text, strlen(text) + 1);
}

static int read_everything(int descriptor, struct buffer *buffer) {
  char chunk[READ_BYTES];
  for (;;) {
    ssize_t received = read(descriptor, chunk, sizeof(chunk));
    if (received == 0) return 1;
    if (received < 0 && errno == EINTR) continue;
    if (received < 0 || !append(buffer, chunk, (size_t)received)) return 0;
  }
}

static int write_everything(int descriptor, const char *bytes, size_t length) {
  while (length > 0) {
    ssize_t written = write(descriptor, bytes, length);
    if (written < 0 && errno == EINTR) continue;
    if (written <= 0) return 0;
    bytes += written;
    length -= (size_t)written;
  }
  return 1;
}

static int is_environment_assignment(const char *argument) {
  return argument[0] != '-' && strchr(argument, '=') != NULL;
}

static int is_answered_by_the_server(const char *module) {
  const char *suffix = strrchr(module, '-');
  return (suffix != NULL && strcmp(suffix, "-dispatcher") == 0) ||
         strcmp(module, "claude-status-line") == 0;
}

static int find_socket(struct sockaddr_un *address) {
  const char *state_home = getenv("XDG_STATE_HOME");
  const char *home = getenv("HOME");
  char directory[PATH_MAX];
  struct stat status;
  if (state_home != NULL && state_home[0] != '\0') {
    snprintf(directory, sizeof(directory), "%s/agent-hooks", state_home);
  } else if (home != NULL) {
    snprintf(directory, sizeof(directory), "%s/.local/state/agent-hooks", home);
  } else {
    return 0;
  }
  if (lstat(directory, &status) != 0 || !S_ISDIR(status.st_mode) ||
      status.st_uid != getuid() || (status.st_mode & 077) != 0) {
    return 0;
  }
  memset(address, 0, sizeof(*address));
  address->sun_family = AF_UNIX;
  int length = snprintf(address->sun_path, sizeof(address->sun_path),
                        "%s/%.12s.sock", directory, BUILD_IDENTITY);
  return length > 0 && (size_t)length < sizeof(address->sun_path);
}

static int claim_server_start(const char *socket_path) {
  char marker[PATH_MAX];
  struct stat status;
  snprintf(marker, sizeof(marker), "%s.started", socket_path);
  if (stat(marker, &status) == 0 &&
      time(NULL) - status.st_mtime < SERVER_START_RETRY_SECONDS) {
    return 0;
  }
  int descriptor = open(marker, O_WRONLY | O_CREAT | O_CLOEXEC, 0600);
  if (descriptor < 0) return 0;
  int claimed = futimes(descriptor, NULL) == 0;
  close(descriptor);
  return claimed;
}

static void start_server(const char *socket_path) {
  if (getpriority(PRIO_PROCESS, 0) != 0 || !claim_server_start(socket_path)) {
    return;
  }
  pid_t starter = fork();
  if (starter > 0) waitpid(starter, NULL, 0);
  if (starter != 0) return;
  setsid();
  if (fork() != 0) _exit(0);
  int null = open("/dev/null", O_RDWR);
  for (int descriptor = 0; descriptor < 3; descriptor++) dup2(null, descriptor);
  for (int descriptor = 3; descriptor < 256; descriptor++) close(descriptor);
  if (chdir("/") != 0) _exit(1);
  execl(INTERPRETER_PATH, INTERPRETER_PATH, "warm_hook_server", socket_path,
        (char *)NULL);
  _exit(1);
}

static int is_acknowledged(int connection) {
  struct pollfd waiting = {.fd = connection, .events = POLLIN};
  char acknowledgement;
  return poll(&waiting, 1, ACKNOWLEDGEMENT_TIMEOUT_MILLISECONDS) == 1 &&
         read(connection, &acknowledgement, 1) == 1;
}

static int connect_to_server(void) {
  struct sockaddr_un address;
  if (!find_socket(&address)) return -1;
  int connection = socket(AF_UNIX, SOCK_STREAM, 0);
  if (connection < 0) return -1;
  fcntl(connection, F_SETFD, FD_CLOEXEC);
  if (connect(connection, (struct sockaddr *)&address, sizeof(address)) != 0) {
    close(connection);
    start_server(address.sun_path);
    return -1;
  }
  if (!is_acknowledged(connection)) {
    close(connection);
    return -1;
  }
  return connection;
}

static int send_request(int connection, char **arguments,
                        const struct buffer *input) {
  char directory[PATH_MAX];
  struct buffer request = {0};
  uint32_t lengths[2] = {0, (uint32_t)input->length};
  if (getcwd(directory, sizeof(directory)) == NULL) return 0;
  if (!append(&request, lengths, sizeof(lengths)) ||
      !append_text(&request, directory)) {
    return 0;
  }
  for (char **argument = arguments; *argument != NULL; argument++) {
    if (!append_text(&request, *argument)) return 0;
  }
  if (!append_text(&request, "")) return 0;
  for (char **variable = environ; *variable != NULL; variable++) {
    if (!append_text(&request, *variable)) return 0;
  }
  lengths[0] = (uint32_t)(request.length - sizeof(lengths));
  memcpy(request.bytes, lengths, sizeof(lengths));
  return append(&request, input->bytes, input->length) &&
         write_everything(connection, request.bytes, request.length);
}

static void answer_and_exit(int connection) {
  struct buffer reply = {0};
  uint32_t header[3];
  if (!read_everything(connection, &reply) || reply.length < sizeof(header)) {
    return;
  }
  memcpy(header, reply.bytes, sizeof(header));
  if (reply.length != sizeof(header) + (size_t)header[1] + header[2]) return;
  const char *output = reply.bytes + sizeof(header);
  int written = write_everything(STDERR_FILENO, output + header[1], header[2]);
  written = write_everything(STDOUT_FILENO, output, header[1]) && written;
  _exit(written || header[0] != 0 ? (int)header[0] : 120);
}

static void give_input_back(const struct buffer *input) {
  char path[PATH_MAX];
  const char *directory = getenv("TMPDIR");
  snprintf(path, sizeof(path), "%s/run-hook-input.XXXXXX",
           directory != NULL && directory[0] != '\0' ? directory : "/tmp");
  int descriptor = mkstemp(path);
  if (descriptor < 0) {
    perror("run-hook: cannot keep the hook input");
    _exit(2);
  }
  unlink(path);
  if (!write_everything(descriptor, input->bytes, input->length) ||
      lseek(descriptor, 0, SEEK_SET) != 0 || dup2(descriptor, 0) != 0) {
    perror("run-hook: cannot keep the hook input");
    _exit(2);
  }
  close(descriptor);
}

static void ask_server(char **arguments) {
  signal(SIGPIPE, SIG_IGN);
  int connection = connect_to_server();
  if (connection >= 0) {
    struct buffer input = {0};
    if (read_everything(STDIN_FILENO, &input) &&
        send_request(connection, arguments, &input)) {
      answer_and_exit(connection);
    }
    close(connection);
    give_input_back(&input);
  }
  signal(SIGPIPE, SIG_DFL);
}

int main(int argument_count, char **arguments) {
  while (argument_count > 1 && is_environment_assignment(arguments[1])) {
    putenv(arguments[1]);
    arguments++;
    argument_count--;
  }
  if (argument_count < 2) {
    fprintf(stderr, "Usage: run-hook [NAME=VALUE...] <hook-module> [args...]\n");
    return 1;
  }
  if (is_answered_by_the_server(arguments[1])) ask_server(arguments + 1);
  arguments[0] = INTERPRETER_PATH;
  execv(INTERPRETER_PATH, arguments);
  perror("run-hook: cannot start " INTERPRETER_PATH);
  return 2;
}
