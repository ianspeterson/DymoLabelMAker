local pluginName, componentName, signalTable, myHandle = select(1, ...)

-- Label Station — fixture diagnostic (read-only)
--
-- Prints everything grandMA3 exposes for one patched fixture, so the property
-- holding the name you want on the label can be identified on this MA version.
-- It reads only: nothing is printed on the printer and nothing in the show is
-- changed.
--
-- Run it, enter one fixture number, then read the output in the command line
-- history and send it back. The last line of each handle says what Label
-- Station's print plugin would put on the label.

local PREFIX = "[LabelStationDiag] "

-- Printf is printf-style, so a "%" in a fixture name or mode would break a
-- concatenated call. Everything goes through "%s".
local function log(msg) Printf("%s", PREFIX .. tostring(msg)) end
local function err(msg) ErrPrintf("%s", PREFIX .. tostring(msg)) end

local DEFAULT_FIXTURE = "1"

-- The properties Label Station reads, in the order the print plugin prefers.
local LABEL_FIELDS = { "NAME", "FIXTURE", "FIXTURETYPE", "TYPE" }

-- Other properties worth seeing next to them.
local EXTRA_FIELDS = {
    "MODE", "MODEDIRECT", "PATCH", "FID", "NO", "INDEX",
    "IDTYPE", "CID", "SUBFIXTUREINDEX", "CLASS", "STAGE",
}

local function try(fn)
    local ok, value = pcall(fn)
    if ok then
        return true, value
    end
    return false, nil
end

local function trim(s)
    s = tostring(s or "")
    s = s:gsub("^%s+", "")
    s = s:gsub("%s+$", "")
    return s
end

-- Readable text for a property value. Object handles (FIXTURETYPE is one)
-- are shown by their name as well as their raw tostring().
local function describe(value)
    if value == nil then
        return "nil"
    end
    local t = type(value)
    if t == "string" or t == "number" or t == "boolean" then
        return tostring(value) .. "  (" .. t .. ")"
    end

    local parts = { "(" .. t .. ")" }
    local ok, text = try(function() return tostring(value) end)
    if ok and trim(text) ~= "" then
        parts[#parts + 1] = "tostring=" .. trim(text)
    end
    for _, prop in ipairs({ "Name", "ShortName" }) do
        local ok2, v = try(function() return value[prop] end)
        if ok2 and v ~= nil and trim(v) ~= "" then
            parts[#parts + 1] = prop .. "=" .. trim(v)
        end
    end
    return table.concat(parts, " | ")
end

-- Every property this MA version exposes, by name and value.
local function dump_all_properties(handle)
    local ok, count = try(function() return handle:PropertyCount() end)
    if not ok or type(count) ~= "number" then
        log("  PropertyCount() is not available here; see the direct reads below")
        return
    end
    log(string.format("  PropertyCount = %d", count))
    for i = 0, count - 1 do
        local okName, name = try(function() return handle:PropertyName(i) end)
        if okName and name ~= nil and trim(name) ~= "" then
            local okValue, value = try(function() return handle:Get(name) end)
            log(string.format("    %-20s = %s", tostring(name),
                okValue and describe(value) or "ERR"))
        end
    end
end

-- Direct property reads, which can differ from Get() and resolve to handles.
local function dump_direct_reads(handle)
    for _, group in ipairs({ LABEL_FIELDS, EXTRA_FIELDS }) do
        for _, field in ipairs(group) do
            local ok, value = try(function() return handle[field] end)
            if ok and value ~= nil and trim(tostring(value)) ~= "" then
                log(string.format("    h.%-16s = %s", field, describe(value)))
            end
        end
    end
end

local function looks_like_placeholder(value)
    -- MA's name for an unnamed fixture, e.g. "Fixture" or "Fixture 702".
    return trim(value):match("^[Ff][Ii][Xx][Tt][Uu][Rr][Ee]%s*%d*$") ~= nil
end

local function value_name(value)
    if value == nil then
        return ""
    end
    local t = type(value)
    if t == "string" or t == "number" then
        return trim(value)
    end
    for _, prop in ipairs({ "Name", "NAME", "name" }) do
        local ok, v = try(function() return value[prop] end)
        if ok and v ~= nil and trim(v) ~= "" then
            return trim(v)
        end
    end
    return ""
end

-- Mirrors the print plugin's resolver, so the output says what would print.
local function label_station_choice(handle)
    for _, field in ipairs(LABEL_FIELDS) do
        local ok, raw = try(function() return handle[field] end)
        if ok then
            local name = value_name(raw)
            if name ~= "" and name ~= "nil" and name ~= "None" and name ~= "<invalid>"
                and not looks_like_placeholder(name) then
                return name, field
            end
        end
    end
    return "", ""
end

local function dump_handle(handle, label)
    log("=== " .. label .. " ===")

    local okAddr, addr = try(function() return handle:Addr() end)
    if okAddr and addr ~= nil then
        log("  Addr: " .. tostring(addr))
    end

    dump_all_properties(handle)
    log("  --- direct reads ---")
    dump_direct_reads(handle)

    local okDump = try(function() handle:Dump() return true end)
    log("  h:Dump() ran: " .. tostring(okDump) .. " (its full output goes to the System Monitor)")

    local name, source = label_station_choice(handle)
    if name ~= "" then
        log("  Label Station would print: " .. name .. "   (from " .. source .. ")")
    else
        log("  Label Station found no usable name here; it would fall back to the fixture type")
    end
end

function Main(display_handle, args)
    log("fixture diagnostic starting (read-only)")

    local okVersion, version = try(function() return Version() end)
    if okVersion and version ~= nil then
        log("grandMA3 version: " .. tostring(version))
    end

    local answer = TextInput("Fixture number to inspect", DEFAULT_FIXTURE)
    if answer == nil or trim(answer) == "" then
        log("cancelled")
        return
    end

    local selection = "Fixture " .. trim(answer)
    log("ObjectList: " .. selection)

    local ok, objects = try(function() return ObjectList(selection) end)
    if not ok or objects == nil then
        err("ObjectList failed for: " .. selection)
        return
    end

    local shown = 0
    for _, handle in pairs(objects) do
        shown = shown + 1
        dump_handle(handle, "fixture handle " .. tostring(shown))
        if shown >= 2 then
            break
        end
    end

    if shown == 0 then
        err("no fixtures found for: " .. selection)
        return
    end

    log("done — send these lines back, saying which value you want on the label")
end

return Main
