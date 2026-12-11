-- PR review: pick a PR, read it in CodeDiff (full tab), comment via Octo.
--
-- <leader>gp picker (gh pr list):
--   enter   -> :CodeDiff pr <n>        (full side-by-side diff, no checkout)
--   ctrl-o  -> :Octo pr edit <n>       (description + conversation; comment there)
--   ctrl-r  -> :Octo review start      (Octo's diff with inline line comments)
--   ctrl-b  -> open in browser

local function open_octo(n, review)
  vim.cmd("Octo pr edit " .. n)
  if not review then
    return
  end
  -- Octo fetches the PR async and only registers the buffer once loaded;
  -- poll for that, then start the review (gives up after ~15s).
  local buf, tries = vim.api.nvim_get_current_buf(), 0
  local function try()
    tries = tries + 1
    local ok, utils = pcall(require, "octo.utils")
    if ok and vim.api.nvim_get_current_buf() == buf and utils.get_current_buffer() then
      vim.cmd("Octo review start")
    elseif tries < 75 and vim.api.nvim_buf_is_valid(buf) then
      vim.defer_fn(try, 200)
    end
  end
  vim.defer_fn(try, 200)
end

local function pr_picker()
  local res = vim
    .system({
      "gh", "pr", "list", "--limit", "100",
      "--json", "number,title,author,headRefName,baseRefName,isDraft,body,updatedAt",
    }, { text = true })
    :wait()
  if res.code ~= 0 then
    vim.notify("gh pr list failed:\n" .. (res.stderr or ""), vim.log.levels.ERROR)
    return
  end
  local prs = vim.json.decode(res.stdout)
  if #prs == 0 then
    vim.notify("No open PRs", vim.log.levels.INFO)
    return
  end

  local items = {}
  for i, pr in ipairs(prs) do
    local author = pr.author and pr.author.login or "?"
    items[i] = {
      idx = i,
      pr = pr,
      text = ("#%d %s %s %s"):format(pr.number, pr.title, author, pr.headRefName),
      preview = {
        ft = "markdown",
        text = ("# #%d %s\n\n`%s` → `%s` · @%s%s\n\n%s"):format(
          pr.number, pr.title, pr.headRefName, pr.baseRefName, author,
          pr.isDraft and " · draft" or "",
          (pr.body or ""):gsub("\r", "")
        ),
      },
    }
  end

  Snacks.picker.pick({
    title = "Pull Requests",
    items = items,
    preview = "preview",
    format = function(item)
      local pr = item.pr
      return {
        { ("#%-5d "):format(pr.number), "SnacksPickerLabel" },
        { pr.isDraft and "[draft] " or "", "Comment" },
        { pr.title .. " " },
        { "@" .. (pr.author and pr.author.login or "?") .. " ", "Special" },
        { pr.headRefName, "Comment" },
      }
    end,
    confirm = function(picker, item)
      picker:close()
      if item then vim.cmd("CodeDiff pr " .. item.pr.number) end
    end,
    actions = {
      octo = function(picker, item)
        picker:close()
        if item then open_octo(item.pr.number) end
      end,
      octo_review = function(picker, item)
        picker:close()
        if item then open_octo(item.pr.number, true) end
      end,
      browser = function(_, item)
        if item then vim.system({ "gh", "pr", "view", "--web", tostring(item.pr.number) }) end
      end,
    },
    win = {
      input = {
        keys = {
          ["<c-o>"] = { "octo", mode = { "n", "i" }, desc = "Octo: conversation" },
          ["<c-r>"] = { "octo_review", mode = { "n", "i" }, desc = "Octo: review w/ comments" },
          ["<c-b>"] = { "browser", mode = { "n", "i" }, desc = "Open in browser" },
        },
      },
    },
  })
end

return {
  {
    "pwntester/octo.nvim",
    -- LazyVim's extra enables Projects v2, which needs gh's read:project scope.
    opts = { default_to_projects_v2 = false },
    keys = {
      { "<leader>gp", pr_picker, desc = "PRs: pick → CodeDiff" },
    },
  },
}
