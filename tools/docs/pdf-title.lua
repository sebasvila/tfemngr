-- Move the document title and its metadata block before the table of contents.
--
-- The first level-1 heading becomes the PDF title. If the next paragraph starts
-- with a bold field such as "**Status:**" or "**Scope:**", it is converted
-- into a compact definition list and moved into the title block as well.
-- Pandoc's generated TOC follows the title block because the template places it
-- after the custom document header.

local function is_break(inline)
  return inline.t == "LineBreak" or
    inline.t == "SoftBreak" or
    (inline.t == "RawInline" and
      inline.format:match("html") and
      inline.text:match("^<br%s*/?>$"))
end

local function is_label(inline)
  if inline.t ~= "Strong" then
    return false
  end
  return pandoc.utils.stringify(inline):match(":%s*$") ~= nil
end

local function split_fields(paragraph)
  local fields = {}
  local current = nil

  for _, inline in ipairs(paragraph.content) do
    if is_label(inline) then
      if current then
        table.insert(fields, current)
      end
      local label = pandoc.utils.stringify(inline):gsub(":%s*$", "")
      current = {
        term = { pandoc.Strong({ pandoc.Str(label) }) },
        content = {},
      }
    elseif current then
      if is_break(inline) then
        table.insert(current.content, pandoc.Space())
      else
        table.insert(current.content, inline)
      end
    end
  end

  if current then
    table.insert(fields, current)
  end
  return fields
end

local function is_metadata_paragraph(block)
  if block.t ~= "Para" then
    return false
  end
  return block.content[1] ~= nil and is_label(block.content[1])
end

local function metadata_list(blocks)
  local items = {}

  for _, block in ipairs(blocks) do
    for _, field in ipairs(split_fields(block)) do
      table.insert(items, {
        field.term,
        { pandoc.Plain(field.content) },
      })
    end
  end

  if #items == 0 then
    return nil
  end
  return pandoc.DefinitionList(items)
end

function Pandoc(doc)
  local blocks = doc.blocks
  local title_index = nil

  for index, block in ipairs(blocks) do
    if block.t == "Header" and block.level == 1 then
      title_index = index
      break
    end
  end

  if not title_index then
    return doc
  end

  local title = blocks[title_index].content
  table.remove(blocks, title_index)
  doc.meta.title = pandoc.MetaInlines(title)

  local metadata_blocks = {}
  local index = title_index
  while index <= #blocks do
    local block = blocks[index]
    if block.t == "Header" then
      break
    end
    if is_metadata_paragraph(block) then
      table.insert(metadata_blocks, block)
      table.remove(blocks, index)
    else
      break
    end
  end

  local list = metadata_list(metadata_blocks)
  if list then
    doc.meta.docmeta = pandoc.MetaBlocks({ list })
  end

  -- Mark the end of the manual front matter (the first level-2 heading).
  for index, block in ipairs(blocks) do
    if block.t == "Header" and block.level == 2 then
      table.insert(blocks, index, pandoc.RawBlock("html", "<!--DOC_FRONTMATTER_END-->"))
      break
    end
  end

  return doc
end
