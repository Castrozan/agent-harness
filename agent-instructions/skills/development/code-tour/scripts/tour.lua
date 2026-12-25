local tour = {}
local namespace = vim.api.nvim_create_namespace("code_tour")
local typing_interval_milliseconds = 15

local function wrapped_lines(text, width)
  local lines, current = {}, ""
  for word in text:gmatch("%S+") do
    if current ~= "" and vim.fn.strdisplaywidth(current .. " " .. word) > width then
      table.insert(lines, current)
      current = word
    else
      current = current == "" and word or current .. " " .. word
    end
  end
  table.insert(lines, current)
  return lines
end

local function stop_typing()
  if _G.code_tour_timer and not _G.code_tour_timer:is_closing() then
    _G.code_tour_timer:close()
  end
  _G.code_tour_timer = nil
end

local function type_note_below(buffer, last_line, title, note, width)
  local lines = wrapped_lines(note, width)
  local total_characters = vim.fn.strchars(table.concat(lines))
  local typed_characters = 0
  local extmark
  local timer = vim.uv.new_timer()
  _G.code_tour_timer = timer
  timer:start(
    0,
    typing_interval_milliseconds,
    vim.schedule_wrap(function()
      if timer:is_closing() then
        return
      end
      if not vim.api.nvim_buf_is_valid(buffer) then
        return stop_typing()
      end
      typed_characters = math.min(typed_characters + 2, total_characters)
      local remaining = typed_characters
      local rendered = { { { "  " .. title, "Title" } } }
      for _, line in ipairs(lines) do
        local visible = vim.fn.strcharpart(line, 0, math.max(remaining, 0))
        remaining = remaining - vim.fn.strchars(line)
        table.insert(rendered, { { "  " .. visible, "DiagnosticInfo" } })
      end
      extmark = vim.api.nvim_buf_set_extmark(buffer, namespace, last_line - 1, 0, {
        id = extmark,
        virt_lines = rendered,
      })
      if typed_characters == total_characters then
        stop_typing()
      end
    end)
  )
end

function tour.clear()
  stop_typing()
  for _, buffer in ipairs(vim.api.nvim_list_bufs()) do
    vim.api.nvim_buf_clear_namespace(buffer, namespace, 0, -1)
  end
  return "cleared"
end

function tour.show(step_path)
  local step = vim.json.decode(table.concat(vim.fn.readfile(step_path), "\n"))
  assert(vim.fn.filereadable(step.file) == 1, "no such file: " .. step.file)
  tour.clear()
  vim.opt.shortmess:append("A")
  vim.cmd.edit(vim.fn.fnameescape(step.file))
  local buffer = vim.api.nvim_get_current_buf()
  local line_count = vim.api.nvim_buf_line_count(buffer)
  assert(
    1 <= step.first and step.first <= step.last and step.last <= line_count,
    ("lines %d to %d are outside %s, which has %d"):format(step.first, step.last, step.file, line_count)
  )
  vim.api.nvim_win_set_cursor(0, { step.first, 0 })
  vim.cmd("normal! zvzt")
  for line = step.first, step.last do
    vim.api.nvim_buf_set_extmark(buffer, namespace, line - 1, 0, { line_hl_group = "Visual" })
  end
  local text_offset = vim.fn.getwininfo(vim.api.nvim_get_current_win())[1].textoff
  local note_width = math.max(20, vim.api.nvim_win_get_width(0) - text_offset - 4)
  type_note_below(buffer, step.last, step.title, step.note, note_width)
  return ("showing %s:%d-%d"):format(step.file, step.first, step.last)
end

return tour
