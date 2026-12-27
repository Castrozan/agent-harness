#define FOR_EACH_EXTENSION_MODULE(APPLY) \
  APPLY(_bisect)                         \
  APPLY(_contextvars)                    \
  APPLY(_datetime)                       \
  APPLY(_heapq)                          \
  APPLY(_json)                           \
  APPLY(_opcode)                         \
  APPLY(_posixsubprocess)                \
  APPLY(_queue)                          \
  APPLY(_random)                         \
  APPLY(_struct)                         \
  APPLY(array)                           \
  APPLY(fcntl)                           \
  APPLY(grp)                             \
  APPLY(math)                            \
  APPLY(select)

#define DECLARE_EXTENSION_MODULE(name) PyMODINIT_FUNC PyInit_##name(void);
#define REGISTER_EXTENSION_MODULE(name) \
  PyImport_AppendInittab(#name, PyInit_##name);

FOR_EACH_EXTENSION_MODULE(DECLARE_EXTENSION_MODULE)

static void register_builtin_extension_modules(void) {
  FOR_EACH_EXTENSION_MODULE(REGISTER_EXTENSION_MODULE)
}
