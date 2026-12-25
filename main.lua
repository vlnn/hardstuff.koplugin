-- SPDX-License-Identifier: AGPL-3.0-only
local Blitbuffer = require("ffi/blitbuffer")
local Device = require("device")
local Event = require("ui/event")
local FootnoteWidget = require("ui/widget/footnotewidget")
local InfoMessage = require("ui/widget/infomessage")
local Size = require("ui/size")
local UIManager = require("ui/uimanager")
local WidgetContainer = require("ui/widget/container/widgetcontainer")
local core = require("hardstuff_core")
local _ = require("gettext")

local SETTING = "hardstuff"
local LEVEL = "hardstuff_level"
local UNLISTED = "hardstuff_unlisted"
local KNOWN = "hardstuff_known"
local UNDEFINED = "hardstuff_undefined"
local WORDS = "words.tsv"
local GLOSSES = "glosses.tsv"
local EASIEST_OFFERED = 5
local SPACING_ONCE_MADE = 180
local MOST_WORDS = 500
local MOST_PAGES_KEPT = 16
local TAP_OVERRIDES = {
    "readerhighlight_tap",
    "tap_top_left_corner",
    "tap_top_right_corner",
    "tap_left_bottom_corner",
    "tap_right_bottom_corner",
    "readerfooter_tap",
    "readerconfigmenu_ext_tap",
    "readerconfigmenu_tap",
    "readermenu_ext_tap",
    "readermenu_tap",
    "tap_forward",
    "tap_backward",
}

local HardStuff = WidgetContainer:extend{
    name = "hardstuff",
    is_doc_only = true,
}

local function read_file(path)
    local file = io.open(path, "rb")
    if not file then
        return nil
    end
    local text = file:read("*a")
    file:close()
    return text
end

function HardStuff:init()
    self.ui.menu:registerToMainMenu(self)
    if Device:isTouchDevice() then
        self.ui:registerTouchZones({
            {
                id = "hardstuff_tap",
                ges = "tap",
                screen_zone = { ratio_x = 0, ratio_y = 0, ratio_w = 1, ratio_h = 1 },
                overrides = TAP_OVERRIDES,
                handler = function(ges) return self:onTap(ges) end,
            },
        })
    end
end

function HardStuff:beside(name)
    return self.path .. "/" .. name
end

function HardStuff:loadWords()
    local text = read_file(self:beside(WORDS))
    if not text then
        self.problem = self:beside(WORDS) .. " is missing: the plugin folder needs its data files, see README.md"
        return
    end
    self.levels, self.listed = core.parse_words(text)
    local glosses = read_file(self:beside(GLOSSES))
    self.shelves = glosses and core.shelved(glosses) or nil
end

function HardStuff:least()
    return math.max(G_reader_settings:readSetting(LEVEL) or EASIEST_OFFERED, EASIEST_OFFERED)
end

function HardStuff:withUnlisted()
    return G_reader_settings:readSetting(UNLISTED) ~= false
end

function HardStuff:withUndefined()
    return G_reader_settings:readSetting(UNDEFINED) ~= false
end

function HardStuff:isReading()
    return self.levels ~= nil and self.settings ~= nil and not self.settings.disabled
end

function HardStuff:forgetPages()
    self.pages, self.pages_kept = {}, 0
end

function HardStuff:spacing()
    local font = self.ui.font
    return font and font.configurable and font.configurable.line_spacing
end

function HardStuff:setSpacing(percent)
    self.ui:handleEvent(Event:new("SetLineSpace", percent))
end

-- earlier versions spread the lines to write hints between them
function HardStuff:giveRoomBack()
    local before, made = self.settings.spacing_before, self.settings.spacing_made or SPACING_ONCE_MADE
    if not before then
        return
    end
    self.settings.spacing_before, self.settings.spacing_made = nil, nil
    self:save()
    if self:spacing() == made then
        self:setSpacing(before)
    end
end

function HardStuff:shownText()
    local screen = Device.screen
    return self.ui.document:getTextFromPositions({ x = 0, y = 0 }, { x = screen:getWidth(), y = screen:getHeight() }, true)
end

function HardStuff:pageOf(shown)
    local document = self.ui.document
    return {
        first = shown.pos0,
        last = shown.pos1,
        next_start = function(pointer) return document:getNextVisibleWordStart(pointer) end,
        word_end = function(pointer) return document:getNextVisibleWordEnd(pointer) end,
        follows = function(one, other) return document:compareXPointers(one, other) == 1 end,
        text = function(one, other) return document:getTextFromXPointers(one, other) end,
    }
end

function HardStuff:isHard()
    local levels, least, with_unlisted, shelves = self.levels, self:least(), self:withUnlisted(), self.shelves
    return function(chunk, opening)
        return core.hard_in(chunk, levels, least, with_unlisted, shelves, opening)
    end
end

function HardStuff:withBoxes(marks)
    for _, mark in ipairs(marks) do
        mark.boxes = self.ui.document:getScreenBoxesFromPositions(mark.pos0, mark.pos1, true) or {}
    end
    return marks
end

function HardStuff:defined(marks)
    local count = 0
    for _, mark in ipairs(marks) do
        count = count + (mark.gloss and 1 or 0)
    end
    return count
end

function HardStuff:readPage()
    local started = os.clock()
    local shown = self:shownText()
    if not (shown and shown.pos0 and shown.pos1) then
        return {}
    end
    local found, words = core.walk(self:pageOf(shown), self:isHard(), MOST_WORDS, self.names)
    local wanted = self:withUndefined() and found or core.defined_only(found)
    local marks = self:withBoxes(core.unknown(wanted, self:known()))
    local took = math.floor((os.clock() - started) * 1000)
    self.last = { words = words, marked = #marks, defined_here = self:defined(marks), took = took }
    return marks
end

function HardStuff:pageKey()
    return tostring(self.ui.document:getXPointer()) .. "|" .. tostring(self.view.view_mode)
end

function HardStuff:keep(key, page)
    if self.pages_kept >= MOST_PAGES_KEPT then
        self:forgetPages()
    end
    self.pages[key] = page
    self.pages_kept = self.pages_kept + 1
    return page
end

function HardStuff:pageShown()
    local key = self:pageKey()
    return self.pages[key] or self:keep(key, self:readPage())
end

function HardStuff:markerSide()
    return Size.line.thick * 2
end

-- a full square promises a footnote; an empty one only says the word is rare
function HardStuff:paintMarker(bb, marker, is_defined)
    if is_defined then
        bb:paintRect(marker.x, marker.y, marker.w, marker.h, Blitbuffer.COLOR_BLACK)
    else
        bb:paintBorder(marker.x, marker.y, marker.w, marker.h, core.outline(marker.w), Blitbuffer.COLOR_BLACK)
    end
end

function HardStuff:paintMarks(bb)
    if not self:isReading() then
        return
    end
    local ok, marks = pcall(self.pageShown, self)
    if not ok then
        self.problem = tostring(marks)
        return
    end
    local spacing, side = self:spacing(), self:markerSide()
    for _, mark in ipairs(marks) do
        local box = core.last_box(mark)
        if box then
            self:paintMarker(bb, core.marker(box, spacing, side), mark.gloss ~= nil)
        end
    end
end

-- KOReader drops a lookup that any input interrupts in its first moments, and the tap that asked for it is still being handled
function HardStuff:lookUp(mark)
    UIManager:nextTick(function()
        self.ui:handleEvent(Event:new("LookupWord", mark.word, false, mark.boxes))
    end)
end

function HardStuff:knowHint(mark)
    return _("Know this word? Tap “") .. core.as_printed(mark.word) .. _("” on the page once more.")
end

function HardStuff:showFootnote(mark)
    local popup
    popup = FootnoteWidget:new{
        html = core.footnote(mark.key, mark.gloss, self:knowHint(mark)),
        doc_font_name = self.ui.font and self.ui.font.font_face,
        doc_font_size = Device.screen:scaleBySize(self.ui.document.configurable.font_size),
        doc_margins = self.ui.document:getPageMargins(),
        dialog = self.view.dialog,
        follow_callback = function()
            UIManager:close(popup)
            self:lookUp(mark)
        end,
        on_tap_close_callback = function(_, ges) self:afterFootnote(mark, ges) end,
    }
    self:letButtonsTurnPages(popup)
    UIManager:show(popup)
end

-- an open footnote takes every key press and knows only Back and Press, so page buttons would do nothing
function HardStuff:letButtonsTurnPages(popup)
    if not Device:hasKeys() then
        return
    end
    popup.key_events.TurnPage = { { Device.input.group.PgFwd }, { Device.input.group.PgBack } }
    popup.onTurnPage = function(_, _, key)
        popup:onClose()
        self.ui:handleEvent(Event:new("KeyPress", key))
        return true
    end
end

function HardStuff:explain(mark)
    if mark.gloss then
        self:showFootnote(mark)
    else
        self:lookUp(mark)
    end
end

function HardStuff:markAt(ges)
    if not (self:isReading() and ges and ges.pos) then
        return nil
    end
    local ok, marks = pcall(self.pageShown, self)
    return ok and core.hit(marks, ges.pos.x, ges.pos.y, self:markerSide() * 2) or nil
end

function HardStuff:onTap(ges)
    local mark = self:markAt(ges)
    if not mark then
        return false
    end
    local ok, problem = pcall(self.explain, self, mark)
    if not ok then
        self.problem = tostring(problem)
    end
    return true
end

function HardStuff:afterFootnote(shown, ges)
    local mark = self:markAt(ges)
    if mark and mark.key == shown.key then
        self:know(mark.key)
    elseif mark then
        self:explain(mark)
    end
end

function HardStuff:known()
    return G_reader_settings:readSetting(KNOWN) or {}
end

function HardStuff:remember(key, is_known)
    local known = self:known()
    known[key] = is_known or nil
    G_reader_settings:saveSetting(KNOWN, known)
    self:repaint()
end

function HardStuff:know(key)
    self:remember(key, true)
    UIManager:show(InfoMessage:new{ text = key .. _(" is known now. Hard stuff → Known words brings it back."), timeout = 3 })
end

function HardStuff:forget(key)
    self:remember(key, false)
end

function HardStuff:showKnown(menu)
    menu.item_table = self:knownItems()
    if #menu.item_table == 0 then
        menu:backToUpperMenu()
    else
        menu:updateItems()
    end
end

function HardStuff:knownItems()
    local items = {}
    for _, key in ipairs(core.sorted_keys(self:known())) do
        table.insert(items, { text = key, keep_menu_open = true, callback = function(menu)
            self:forget(key)
            self:showKnown(menu)
        end })
    end
    return items
end

function HardStuff:save()
    self.ui.doc_settings:saveSetting(SETTING, self.settings)
end

function HardStuff:repaint()
    self:forgetPages()
    UIManager:setDirty(self.view.dialog, "ui")
end

function HardStuff:onReaderReady()
    if not (self.ui.rolling and core.is_english((self.ui.doc_props or {}).language)) then
        return
    end
    self.settings = self.ui.doc_settings:readSetting(SETTING) or {}
    self.settings.looked_up = nil
    self.names = {}
    self:forgetPages()
    self:loadWords()
    self.view:registerViewModule(SETTING, { paintTo = function(_, bb) self:paintMarks(bb) end })
    UIManager:nextTick(function() self:giveRoomBack() end)
end

function HardStuff:onDocumentRerendered()
    self:forgetPages()
end

HardStuff.onDocumentPartiallyRerendered = HardStuff.onDocumentRerendered
HardStuff.onUpdatePos = HardStuff.onDocumentRerendered

function HardStuff:toggle()
    self.settings.disabled = not self.settings.disabled or nil
    self:save()
    self:repaint()
end

function HardStuff:setLevel(least)
    G_reader_settings:saveSetting(LEVEL, least)
    self:repaint()
end

function HardStuff:toggleUndefined()
    G_reader_settings:saveSetting(UNDEFINED, not self:withUndefined())
    self:repaint()
end

function HardStuff:toggleUnlisted()
    G_reader_settings:saveSetting(UNLISTED, not self:withUnlisted())
    self:repaint()
end

function HardStuff:status()
    local last = self.last or {}
    return core.report{
        problem = self.problem,
        listed = self.listed or 0,
        defined = self.shelves ~= nil,
        least = self:least(),
        with_unlisted = self:withUnlisted(),
        words = last.words,
        marked = last.marked,
        defined_here = last.defined_here,
        took = last.took,
    }
end

function HardStuff:showStatus()
    UIManager:show(InfoMessage:new{ text = self:status() })
end

function HardStuff:levelItems()
    local items = {}
    for least = EASIEST_OFFERED, #core.LEVELS do
        table.insert(items, {
            text = core.level_name(least),
            radio = true,
            checked_func = function() return self:least() == least end,
            callback = function() self:setLevel(least) end,
        })
    end
    return items
end

function HardStuff:addToMainMenu(menu_items)
    menu_items.hardstuff = {
        text = _("Hard stuff"),
        sorting_hint = "more_tools",
        enabled_func = function() return self.settings ~= nil end,
        sub_item_table = {
            {
                text = _("Mark hard words in this book"),
                checked_func = function() return self.settings ~= nil and not self.settings.disabled end,
                callback = function() self:toggle() end,
            },
            {
                text_func = function() return _("Level: ") .. core.level_name(self:least()) end,
                sub_item_table = self:levelItems(),
            },
            {
                text = _("Also words outside the list"),
                checked_func = function() return self:withUnlisted() end,
                callback = function() self:toggleUnlisted() end,
            },
            {
                text = _("Also words that have no footnote"),
                checked_func = function() return self:withUndefined() end,
                callback = function() self:toggleUndefined() end,
            },
            {
                text = _("Known words (tap one to mark it again)"),
                enabled_func = function() return next(self:known()) ~= nil end,
                sub_item_table_func = function() return self:knownItems() end,
            },
            {
                text = _("Status"),
                keep_menu_open = true,
                callback = function() self:showStatus() end,
            },
        },
    }
end

return HardStuff
