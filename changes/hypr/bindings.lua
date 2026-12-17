
-- Japanese IME
o.bind("Henkan", "日本語入力", "fcitx5-remote -o")
o.bind("Muhenkan", "英数入力", "fcitx5-remote -c")

-- Keep account selection and avoid the packaged codex -c override.
local agent_cmd = [[omarchy-launch-tui --app-id=org.omarchy.agent env PATH="$HOME/.local/state/omarchy/agent-accounts/bin:$HOME/.config/omarchy/codex-voice:/usr/lib/openai-codex/bin:$PATH" omarchy-agent --inline --pick]]
o.bind("SUPER + D", "New AI window", agent_cmd)
o.rebind("SUPER + SHIFT + CTRL + A", "Agent", agent_cmd)

-- AeroSpace: Mac keymap and cycle-layout.py patterns.
hl.config({ general = { gaps_in = 1, gaps_out = 0, border_size = 2 }, input = { follow_mouse = 1 } })
for i = 1, 6 do
  o.bind("F" .. i, "Workspace " .. i, o.workspaces.focus(i))
  o.bind("ALT + F" .. i, "Move and follow " .. i, o.workspaces.move_window(i, true))
end
o.bind("ALT + F", "Full screen", hl.dsp.window.fullscreen({ mode = "fullscreen" }))

local states = {}
local function patterns(n)
  local p = {{false, 0}}
  if n == 2 then return {p[1], {true, 0}} end
  if n >= 4 then p[#p+1] = {false, math.ceil(n/2)} end
  for _, vertical in ipairs({false, true}) do
    p[#p+1] = {vertical, 1}
    p[#p+1] = {vertical, n-1}
  end
  return p
end

local function arrange(ctx)
  local targets, a = ctx.targets, ctx.area
  local n = #targets
  if n == 0 then return end
  local w = targets[1].window
  local s = w and w.workspace and states[w.workspace.id] or {}
  if s.n ~= n then s = {} end
  local p = patterns(n)[s.n == n and s.index or 1]
  local vertical, cut = p[1], p[2]
  local count = cut == 0 and n or 2
  local length = vertical and a.h or a.w
  local depth = vertical and a.w or a.h
  local unit = length/count
  local delta = math.max(-unit*0.75, math.min(unit*0.75, s.delta or 0))
  local pos, i = 0, 1
  for g = 1, count do
    local num = cut == 0 and 1 or (g == 1 and cut or n-cut)
    local width = unit + (g == s.group and delta or -delta/math.max(1,count-1))
    for j = 1, num do
      local off = depth*(j-1)/num
      targets[i]:place(vertical and {x=a.x+off,y=a.y+pos,w=depth/num,h=width}
        or {x=a.x+pos,y=a.y+off,w=width,h=depth/num})
      i = i+1
    end
    pos = pos+width
  end
end
-- Alternate names to request a fresh calculation after key presses.
for _, name in ipairs({"aerotile", "aerotile2"}) do
  hl.layout.register(name, {recalculate=arrange})
end
local function change(action)
  local ws, active = hl.get_active_workspace(), hl.get_active_window()
  if not ws or not active or active.floating or ws.has_fullscreen or ws.id < 1 then return end
  local windows = {}
  for _, w in ipairs(hl.get_workspace_windows(tostring(ws.id))) do
    if w.mapped and not w.hidden and not w.floating then windows[#windows+1] = w end
  end
  local n = #windows
  if n < 2 then return end
  local custom = ws.tiled_layout == "lua:aerotile" or ws.tiled_layout == "lua:aerotile2"
  local s = custom and states[ws.id]
  local options = patterns(n)
  if not s or s.n ~= n then
    local x, y = {}, {}
    for _, w in ipairs(windows) do
      x[w.at.x] = (x[w.at.x] or 0)+1
      y[w.at.y] = (y[w.at.y] or 0)+1
    end
    local index = 0
    for k, p in ipairs(options) do
      local groups = p[1] and y or x
      local keys = {}
      for key in pairs(groups) do keys[#keys+1] = key end
      table.sort(keys)
      if (p[2] == 0 and #keys == n) or (#keys == 2 and groups[keys[1]] == p[2]) then index=k break end
    end
    s = {n=n,index=index}
  end
  if action == "cycle" then s.index = s.index % #options + 1 end
  if s.index == 0 then s.index = 1 end
  if type(action) == "number" then
    if not custom then
      local vertical = options[s.index][1]
      hl.dispatch(hl.dsp.window.resize({x=vertical and 0 or action,y=vertical and action or 0,relative=true}))
      return
    end
    local axis = options[s.index][1] and "y" or "x"
    local before, group = {}, 1
    for _, w in ipairs(windows) do
      local v = w.at[axis]
      if v < active.at[axis] and not before[v] then before[v]=true group=group+1 end
    end
    s.delta = (s.group == group and s.delta or 0) + action
    s.group = group
  else
    s.delta = 0
  end
  states[ws.id] = s
  hl.workspace_rule({workspace=tostring(ws.id),layout=ws.tiled_layout == "lua:aerotile" and "lua:aerotile2" or "lua:aerotile"})
end
o.bind("ALT + G", "Cycle tiled layouts", function() change("cycle") end)
o.bind("ALT + code:19", "Balance tiles", function() change("balance") end)
o.bind("ALT + code:20", "Shrink tile", function() change(-100) end)
o.bind("ALT + code:21", "Grow tile", function() change(100) end)

-- Keep display handling without locking on lid close.
o.rebind("switch:on:Lid Switch", nil, "omarchy-hyprland-monitor-clamshell", { locked = true })
dofile(os.getenv("HOME") .. "/.config/omarchy/cmus-voice/bindings.lua")
