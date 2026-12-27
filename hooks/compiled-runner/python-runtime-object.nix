{
  python,
  runCommandCC,
  stdenv,
}:
let
  relocatableLinkFlags =
    if stdenv.hostPlatform.isDarwin then
      "-Wl,-all_load"
    else
      "-flinker-output=nolto-rel -Wl,--whole-archive";
in
runCommandCC "agent-hook-python-runtime.o" { } ''
  tar --extract --file ${python.src} --strip-components 1
  for module in \
    _bisectmodule _contextvarsmodule _datetimemodule _heapqmodule _json _opcode \
    _posixsubprocess _queuemodule _randommodule _struct arraymodule fcntlmodule \
    grpmodule mathmodule selectmodule; do
    $CC -O2 -fPIC -DPy_BUILD_CORE_BUILTIN \
      -I${python}/include/python3.12 -I${python}/include/python3.12/internal -IModules \
      -c "Modules/$module.c" -o "extension_$module.o"
  done
  $CC -r -nostdlib ${relocatableLinkFlags} extension_*.o \
    ${python}/lib/python3.12/config-3.12*/libpython3.12.a -o "$out"
''
