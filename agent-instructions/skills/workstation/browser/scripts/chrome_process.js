ObjC.import("AppKit");
ObjC.import("ScriptingBridge");

const Descriptor = $.NSAppleEventDescriptor;
const WAIT_FOR_REPLY = 3;
const REPLY_SECONDS = 15;
const FOCUS_WATCH_MILLISECONDS = 1500;
const FOCUS_SETTLE_MILLISECONDS = 400;
const POLL_INTERVAL_SECONDS = 0.01;

function fourCharacterCode(text) {
  return [...text].reduce((code, character) => code * 256 + character.charCodeAt(0), 0);
}

function typeDescriptor(text) {
  return Descriptor.descriptorWithTypeCode(fourCharacterCode(text));
}

function enumDescriptor(text) {
  return Descriptor.descriptorWithEnumCode(fourCharacterCode(text));
}

function recordDescriptor(fields, recordType) {
  const record = Descriptor.recordDescriptor;
  for (const [key, value] of Object.entries(fields))
    record.setDescriptorForKeyword(value, fourCharacterCode(key));
  return recordType ? record.coerceToDescriptorType(fourCharacterCode(recordType)) : record;
}

function elements(owner, name) {
  const collection = owner.valueForKey(name);
  return Array.from({ length: collection.count }, (_, index) => collection.objectAtIndex(index));
}

function property(object, name) {
  return ObjC.unwrap(object.valueForKey(name));
}

function listWindows(processIdentifier) {
  const chrome = $.SBApplication.applicationWithProcessIdentifier(processIdentifier);
  return elements(chrome, "windows")
    .filter((window) => property(window, "mode") === "normal")
    .map((window) => ({
      id: Number(property(window, "id")),
      active: Number(property(window.valueForKey("activeTab"), "id")),
      tabs: elements(window, "tabs").map((tab) => Number(property(tab, "id"))),
      urls: elements(window, "tabs").map((tab) => String(property(tab, "URL"))),
    }));
}

function frontmostProcessIdentifier() {
  return $.NSWorkspace.sharedWorkspace.frontmostApplication.processIdentifier;
}

function frontmostApplication() {
  const application = Application("System Events").processes.whose({
    unixId: frontmostProcessIdentifier(),
  })[0];
  return { application, processIdentifier: application.unixId() };
}

function returnFocus(processIdentifier, application) {
  const deadline = Date.now() + FOCUS_WATCH_MILLISECONDS;
  while (Date.now() < deadline) {
    if (frontmostProcessIdentifier() === processIdentifier) {
      application.frontmost = true;
      return;
    }
    $.NSRunLoop.currentRunLoop.runUntilDate(
      $.NSDate.dateWithTimeIntervalSinceNow(POLL_INTERVAL_SECONDS),
    );
  }
}

function openTab(processIdentifier, windowIdentifier, url) {
  const window = recordDescriptor(
    {
      want: typeDescriptor("cwin"),
      form: enumDescriptor("ID  "),
      seld: Descriptor.descriptorWithString(windowIdentifier),
      from: Descriptor.nullDescriptor,
    },
    "obj ",
  );
  const event =
    Descriptor.appleEventWithEventClassEventIDTargetDescriptorReturnIDTransactionID(
      fourCharacterCode("core"),
      fourCharacterCode("crel"),
      Descriptor.descriptorWithProcessIdentifier(processIdentifier),
      -1,
      0,
    );
  event.setParamDescriptorForKeyword(typeDescriptor("CrTb"), fourCharacterCode("kocl"));
  event.setParamDescriptorForKeyword(
    recordDescriptor({ kobj: window, kpos: enumDescriptor("end ") }, "insl"),
    fourCharacterCode("insh"),
  );
  event.setParamDescriptorForKeyword(
    recordDescriptor({ "URL ": Descriptor.descriptorWithString(url) }),
    fourCharacterCode("prdt"),
  );
  const user = frontmostApplication();
  const reply = event.sendEventWithOptionsTimeoutError(WAIT_FOR_REPLY, REPLY_SECONDS, Ref());
  const tab = reply.paramDescriptorForKeyword(fourCharacterCode("----"));
  if (tab.isNil()) throw new Error("Chrome did not create the tab");
  if (user.processIdentifier !== processIdentifier)
    returnFocus(processIdentifier, user.application);
  return Number(
    ObjC.unwrap(tab.descriptorForKeyword(fourCharacterCode("seld")).stringValue),
  );
}

function keepFocus(processIdentifier) {
  const user = frontmostApplication();
  const output = $.NSFileHandle.fileHandleWithStandardOutput;
  output.writeData($("ready\n").dataUsingEncoding($.NSUTF8StringEncoding));
  if (user.processIdentifier === processIdentifier) return;
  let deadline = Date.now() + FOCUS_WATCH_MILLISECONDS;
  while (Date.now() < deadline) {
    if (frontmostProcessIdentifier() === processIdentifier) {
      user.application.frontmost = true;
      deadline = Date.now() + FOCUS_SETTLE_MILLISECONDS;
    }
    $.NSRunLoop.currentRunLoop.runUntilDate(
      $.NSDate.dateWithTimeIntervalSinceNow(POLL_INTERVAL_SECONDS),
    );
  }
}

function run([operation, processIdentifier, ...details]) {
  const actions = { list: listWindows, open: openTab, keepFocus };
  return JSON.stringify(actions[operation](Number(processIdentifier), ...details));
}
