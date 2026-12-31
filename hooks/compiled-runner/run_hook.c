#include <Python.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define PYTHON_ENVIRONMENT "@pythonEnvironment@"
#define PYTHON_LIBRARY PYTHON_ENVIRONMENT "/lib/python3.12"

#include "builtin_extension_modules.h"

extern const struct _frozen embedded_python_modules[];

static const char *const launch_hook_module =
    "import hook_module_launcher\n"
    "hook_module_launcher.main()\n";

static void exit_on_failure(PyStatus status) {
  if (PyStatus_Exception(status)) {
    Py_ExitStatusException(status);
  }
}

static void export_tool_paths(void) {
  setenv("DOTFILES_HOOK_RUNNER", HOOK_RUNNER_PATH, 1);
  setenv("DOTFILES_WELLPUT_HOOK", "@wellputReplyHook@", 1);
  setenv("DOTFILES_CODE_SHAPE_RUFF", "@codeShapeRuff@", 1);
  setenv("DOTFILES_CODE_SHAPE_BIOME", "@codeShapeBiome@", 1);
  setenv("DOTFILES_CODE_SHAPE_AST_GREP", "@codeShapeAstGrep@", 1);
}

static void set_bytecode_cache_directory(PyConfig *config) {
  char directory[PATH_MAX];
  const char *cache_home = getenv("XDG_CACHE_HOME");
  const char *home = getenv("HOME");
  if (cache_home != NULL && cache_home[0] != '\0') {
    snprintf(directory, sizeof(directory), "%s/claude-code-hooks/pycache",
             cache_home);
  } else if (home != NULL) {
    snprintf(directory, sizeof(directory), "%s/.cache/claude-code-hooks/pycache",
             home);
  } else {
    return;
  }
  exit_on_failure(
      PyConfig_SetBytesString(config, &config->pycache_prefix, directory));
}

static void append_module_search_path(PyConfig *config, const wchar_t *path) {
  exit_on_failure(PyWideStringList_Append(&config->module_search_paths, path));
}

static void initialize_interpreter(int argument_count, char **arguments) {
  PyPreConfig preconfiguration;
  PyPreConfig_InitIsolatedConfig(&preconfiguration);
  preconfiguration.utf8_mode = 1;
  exit_on_failure(Py_PreInitialize(&preconfiguration));

  PyConfig config;
  PyConfig_InitIsolatedConfig(&config);
  config.site_import = 0;
  config.parse_argv = 0;
  config.install_signal_handlers = 1;
  config.module_search_paths_set = 1;
  append_module_search_path(&config, L"" PYTHON_LIBRARY);
  append_module_search_path(&config, L"" PYTHON_LIBRARY "/lib-dynload");
  append_module_search_path(&config, L"" PYTHON_LIBRARY "/site-packages");
  exit_on_failure(
      PyConfig_SetBytesString(&config, &config.home, PYTHON_ENVIRONMENT));
  exit_on_failure(PyConfig_SetBytesString(&config, &config.executable,
                                          PYTHON_ENVIRONMENT "/bin/python3"));
  set_bytecode_cache_directory(&config);
  exit_on_failure(PyConfig_SetBytesArgv(&config, argument_count, arguments));
  exit_on_failure(Py_InitializeFromConfig(&config));
  PyConfig_Clear(&config);
}

static int is_environment_assignment(const char *argument) {
  return argument[0] != '-' && strchr(argument, '=') != NULL;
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
  export_tool_paths();
  register_builtin_extension_modules();
  PyImport_FrozenModules = embedded_python_modules;
  initialize_interpreter(argument_count - 1, arguments + 1);
  return PyRun_SimpleString(launch_hook_module) != 0;
}
