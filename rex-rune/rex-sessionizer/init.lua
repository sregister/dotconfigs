-- Local Rune action: reply to the client that pressed the shortcut, not a named client.
rex.action{
  name = 'workspace_picker',
  title = 'Switch or create workspace',
  run = function(ctx)
    local script = os.getenv('HOME') .. '/system-quirks/rex-sessionizer/picker.py'
    local result, err = rex.exec({'/usr/bin/python3', script, ctx.session_id}, {timeout = 28})
    if not result then error(tostring(err), 0) end
    if not result.ok then error(result.stderr, 0) end
    local id = result.stdout:match('^(session:[%x%-]+)%s*$')
    if id and id ~= ctx.session_id then
      rex.client.queue('session.select', {session_id = id})
    end
  end,
}
rex.bind('ctrl+f', 'workspace_picker')
-- Bypass the picker when a TUI needs its own Ctrl+F.
rex.bind('ctrl+alt+f', 'pane.send_key', {key = 'ctrl+f'})
