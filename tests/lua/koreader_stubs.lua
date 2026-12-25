local painted, shown, saved = {}, {}, {}
SETTINGS = {}

local function widget() return { extend = function(_, o) o.__index = o; o.new = function(c, i) return setmetatable(i, c) end; return o end } end

local function reader(path)
    local text = FILES[path]
    return text and { read = function() return text end, close = function() end } or nil
end

package.preload["ffi/blitbuffer"] = function() return { COLOR_BLACK = "black" } end
package.preload["device"] = function()
    local screen = { getWidth = function() return 600 end, getHeight = function() return 800 end, scaleBySize = function(_, size) return size * 2 end }
    local input = { group = { PgFwd = { "RPgFwd", "LPgFwd" }, PgBack = { "RPgBack", "LPgBack" } } }
    return { screen = screen, input = input, isTouchDevice = function() return true end, hasKeys = function() return HAS_KEYS end }
end
package.preload["ui/widget/footnotewidget"] = function()
    local function shown(_, popup)
        popup.key_events = {}
        popup.onClose = function() CLOSED = CLOSED + 1 end
        table.insert(FOOTNOTES, popup)
        return popup
    end
    return { new = shown }
end
package.preload["ui/event"] = function() return { new = function(_, name, ...) return { name = name, args = { ... } } end } end
package.preload["ui/widget/infomessage"] = function() return { new = function(_, o) table.insert(shown, o.text); return o end } end
package.preload["ui/size"] = function() return { line = { thick = 2 } } end
package.preload["ui/uimanager"] = function()
    local nothing = function() end
    return { show = nothing, close = nothing, setDirty = nothing, nextTick = function(_, task) task() end }
end
package.preload["ui/widget/container/widgetcontainer"] = widget
package.preload["gettext"] = function() return function(text) return text end end
io = { open = function(path) return reader(path) end }
G_reader_settings = {
    readSetting = function(_, key) return SETTINGS[key] end,
    saveSetting = function(_, key, value) SETTINGS[key] = value end,
}
return painted, shown, saved
