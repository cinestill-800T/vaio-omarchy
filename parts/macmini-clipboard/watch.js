ObjC.import('AppKit')
const board = $.NSPasteboard.generalPasteboard
const output = $.NSFileHandle.fileHandleWithStandardOutput
function send(line) {
    output.writeData($(line + '\n').dataUsingEncoding($.NSUTF8StringEncoding))
}
function copyChange(version) {
    const value = board.stringForType($.NSPasteboardTypeString)
    if (!value.isNil() && board.changeCount === version && value.length > 0) {
        const bytes = value.dataUsingEncoding($.NSUTF8StringEncoding)
        send('text ' + ObjC.unwrap(bytes.base64EncodedStringWithOptions(0)))
    }
}
let last = board.changeCount
send('ready')
let ticks = 0
while (true) {
    delay(0.35)
    const current = board.changeCount
    if (current !== last) {
        copyChange(current)
        last = current
    }
    if (++ticks === 30) {
        send('ping')
        ticks = 0
    }
}
