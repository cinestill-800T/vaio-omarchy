
-- Rotate the focused window's gradient once every eight seconds.
hl.config({
  general = {
    col = {
      active_border = {
        colors = { "rgba(36e4d9ff)", "rgba(649dffff)", "rgba(b28affff)", "rgba(ff76baff)" },
        angle = 45,
      },
    },
  },
})
hl.animation({ leaf = "borderangle", enabled = true, speed = 80, bezier = "linear", style = "loop" })

-- Keep AI prompts opaque even when unfocused.
hl.window_rule({
  match = { class = "^org\\.omarchy\\.agent$" },
  opacity = "1 override 1 override 1 override",
  force_rgbx = true,
})
