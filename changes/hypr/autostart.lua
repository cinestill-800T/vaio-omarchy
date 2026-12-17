
local app_spaces = { chatgpt = 5, steam = 6 }
for class, id in pairs(app_spaces) do
  o.window("^" .. class .. "$", { workspace = tostring(id) .. " silent" })
end
hl.on("window.move_to_workspace", function(w, ws)
  local id = w and app_spaces[w.class]
  if id and ws and ws.id ~= id then
    hl.dispatch(hl.dsp.window.move({ workspace = tostring(id), follow = false, window = "address:" .. w.address }))
  end
end)

-- Mac mini cmus: named workspace, only while the playback widget has a viewer.
o.window("^org[.]vaio[.]cmus$", { workspace = "name:cmus silent", fullscreen = true })
