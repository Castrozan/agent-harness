local terminal_creator = "com.superlogical.terminal"
local state_methods = { "program_status", "process", "program_resume_records" }

local view, view_failure = rex.call("session.view", { session_id = rex.session_id })
if view_failure ~= nil then
  error(view_failure, 0)
end

local blocks = {}
for _, window in ipairs(view.windows or {}) do
  for _, layer in ipairs(window.layers or {}) do
    for _, block in ipairs(layer.blocks or {}) do
      if block.creator_name == terminal_creator then
        local snapshot = { block_id = block.block_id, window_id = window.window_id, window_label = window.label }
        for _, method in ipairs(state_methods) do
          local answer, failure = rex.call("block.method", {
            session_id = rex.session_id,
            block_id = block.block_id,
            method = method,
            args = {},
          })
          if failure == nil then
            snapshot[method] = answer
          end
        end
        blocks[#blocks + 1] = snapshot
      end
    end
  end
end

return { blocks = blocks }
