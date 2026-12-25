function(plugin_class, painted, saved, language, kept)
    local function at(pointer) return tonumber(pointer:match("%d+")) end
    local function order(pointer) return at(pointer) * 2 + (pointer:sub(1, 1) == "e" and 1 or 0) end
    local document = {
        configurable = { font_size = 11 },
        getXPointer = function() return "top" end,
        getPageMargins = function() return { left = 10, right = 10, top = 10, bottom = 10 } end,
        getTextFromPositions = function()
            WALKS = WALKS + 1
            return { text = table.concat(PAGE_WORDS, " "), pos0 = "s1", pos1 = "e" .. #PAGE_WORDS }
        end,
        getNextVisibleWordStart = function(_, pointer) return at(pointer) < #PAGE_WORDS and "s" .. (at(pointer) + 1) or nil end,
        getNextVisibleWordEnd = function(_, pointer) return "e" .. at(pointer) end,
        compareXPointers = function(_, one, other)
            if order(other) == order(one) then return 0 end
            return order(other) > order(one) and 1 or -1
        end,
        getTextFromXPointers = function(_, one) return PAGE_WORDS[at(one)] end,
        getScreenBoxesFromPositions = function(_, one) return { { x = 100, y = at(one) * 60, w = 18, h = 36 } } end,
    }
    local view = { view_mode = "page", dialog = {}, registerViewModule = function(self, _, module) self.module = module end }
    local font = { font_face = "Book Serif", configurable = { line_spacing = SPACING or 100 } }
    local plugin
    local ui = {
        rolling = {}, document = document, doc_props = { language = language }, font = font,
        menu = { registerToMainMenu = function() end },
        registerTouchZones = function(_, zones) ZONES = zones end,
        doc_settings = {
            readSetting = function() return next(kept) and kept or nil end,
            saveSetting = function(_, key, value) saved[key] = value end,
        },
        handleEvent = function(_, event)
            table.insert(EVENTS, event)
            if event.name == "SetLineSpace" then
                font.configurable.line_spacing = event.args[1]
                plugin:onUpdatePos()
            end
        end,
    }
    plugin = plugin_class:new{ ui = ui, view = view, path = "/plugins/hardstuff.koplugin" }
    plugin:init()
    plugin:onReaderReady()
    local bb = {
        paintRect = function(_, x, y, w, h) table.insert(painted, { x = x, y = y, w = w, h = h }) end,
        paintBorder = function(_, x, y, w, h, border) table.insert(painted, { x = x, y = y, w = w, h = h, border = border }) end,
    }
    return plugin, function()
        while #painted > 0 do table.remove(painted) end
        if view.module then view.module:paintTo(bb, 0, 0) end
        return #painted
    end
end
