local script = 'python3 ' .. os.getenv('HOME') .. '/.config/omarchy/cmus-voice/voice.py '
local special = false
local function press()
  local w = hl.get_active_window()
  special = w and (w.class == 'org.vaio.cmus' or w.class == 'org.vaio.musicprompt')
  if special then
    os.remove(os.getenv('XDG_RUNTIME_DIR') .. '/cmus-voice-stop')
    hl.exec_cmd(script .. 'start')
  else
    hl.exec_cmd('omarchy-dictation start')
  end
end
local function release()
  hl.exec_cmd(special and script .. 'stop' or 'omarchy-dictation stop')
  special = false
end
hl.unbind('ALT + Alt_R')
o.bind_hold('ALT + Alt_R', 'Start dictation (push-to-talk)', press,
            'Stop dictation (push-to-talk)', release, { ignore_mods = true })
o.window('^org[.]vaio[.]musicprompt$', {
  float = true,
  size = { '(monitor_w*4/5)', '(monitor_h*2/5)' },
  move = { '(monitor_w-window_w)/2', '(monitor_h-window_h-40)' },
})
