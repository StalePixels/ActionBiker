-- Runs in the Next, as a probe of pinesy-harness. It makes the choice in the
-- menu, gives the game keys and pokes by tick, and writes the state at the start
-- of each tick as test/rules/host.c does. next.py starts it.
--   BIKER_MAP     the link map of the NEX
--   BIKER_LOG     the file to write
--   BIKER_KEYS    a file with one byte of KEY_* for each tick
--   BIKER_SEED    the random seed
--   BIKER_POKES   "tick:name=value ..."
--   BIKER_SNAPS   "tick tick ...": pictures to save. A tick can have a wait: "120+0.5", in seconds
--   BIKER_FRAMES  a file for the time that each picture takes
--   BIKER_SOUND   a file for the times of each change of the speaker
--   BIKER_SPRITES a file for the bytes that go to sprite memory, with the state
--   BIKER_CONTROL the choice in the menu, 5 without it
--   BIKER_HOLD    seconds to stay in the menu
--   BIKER_WORST   all vehicles are put in the window at each tick
--   BIKER_60      the video goes to 60 Hz before the program starts
--   BIKER_LAYER2  ticks at which to save Layer 2 (the `layer2` step of the harness)
local pinesy = ...
local m = manager.machine
local cpu = m.devices[":maincpu"]
local mem, ports = cpu.spaces["program"], cpu.spaces["io"]
local out = assert(io.open(os.getenv("BIKER_LOG"), "wb"))
local f = assert(io.open(os.getenv("BIKER_KEYS"), "rb"))
local keys = f:read("a")
f:close()
local at = {}
for l in io.lines(os.getenv("BIKER_MAP")) do
    local n, a = l:match("^_(%w[%w_]*)%s+= %$(%x+)")
    if n then at[n] = tonumber(a, 16) end
end
local function get(n, o) return mem:read_u8((at[n] & 0xffff) + (o or 0)) end
local function word(n, o) return get(n, o) | get(n, (o or 0) + 1) << 8 end
local pokes, snaps, layers = {}, {}, {}
for t, n, v in (os.getenv("BIKER_POKES") or ""):gmatch("(%d+):([%w_]+)=(%d+)") do
    t = tonumber(t); pokes[t] = pokes[t] or {}
    table.insert(pokes[t], { n, tonumber(v) })
end
for t in (os.getenv("BIKER_SNAPS") or ""):gmatch("%S+") do
    local n, w = t:match("^(%d+)%+?([%d.]*)$")
    n = tonumber(n); snaps[n] = snaps[n] or {}
    table.insert(snaps[n], tonumber(w) or 0)
end
for t in (os.getenv("BIKER_LAYER2") or ""):gmatch("%d+") do layers[tonumber(t)] = true end

local in_menu = false
local tick, down, stopped, waiting_snaps = 0, 0, false, {}
local started = false
local control = tonumber(os.getenv("BIKER_CONTROL") or "5")
local rows = control == 1 and { [0x7f] = { [0x08] = 1, [0x04] = 2, [0x01] = 16 }, [0xfd] = { [0x01] = 4 }, [0xfe] = { [0x02] = 8 } }
    or control == 3 and { [0xef] = { [0x10] = 1, [0x08] = 2, [0x02] = 4, [0x04] = 8, [0x01] = 16 } }
    or control ~= 5 and {} or { [0xf7] = { [0x10] = 1 }, [0xef] = { [0x04] = 2, [0x08] = 4, [0x10] = 8 }, [0x7f] = { [0x01] = 16 } }
port_tap = ports:install_read_tap(0x00fe, 0xfffe, "ports", function(a, v)
    if a & 0xff ~= 0xfe or stopped then return end
    local row, bits = a >> 8, 0
    if not started then
        if in_menu and row == 0xf7 and m.time:as_double() >= in_menu then return (v | 0x1f) & ~(1 << (control - 1)) end
        return
    end
    for mask, k in pairs(rows[row] or {}) do
        if down & k ~= 0 then bits = bits | mask end
    end
    return (v | 0x1f) & ~bits
end)

stick_tap = ports:install_read_tap(0x001f, 0xff1f, "stick", function(a, v)
    if a & 0xff ~= 0x1f or not started then return end
    if control ~= 2 and control ~= 4 then return 0 end
    return (down & 1 ~= 0 and 2 or 0) | (down & 2 ~= 0 and 1 or 0) | (down & 4 ~= 0 and 8 or 0) | (down & 8 ~= 0 and 4 or 0)
        | (down & 16 ~= 0 and 16 or 0)
end)

local bases = { [0] = 0x75c8, 0x5c09, 0x5b09 }
local function state()
    local pic = get("bike_pic")
    pic = pic < 8 and bases[get("bike_set")] + 32 * pic or ({ [8] = 0x76c8, [9] = 0x76e8, [10] = 0xdd4e })[pic]
    local t = { word("seed") & 255, word("seed") >> 8, word("score") & 255, word("score") >> 8, word("high") & 255,
        word("high") >> 8, pic & 255, pic >> 8, bases[get("bike_set")] & 255, bases[get("bike_set")] >> 8 }
    for _, n in ipairs { "chance", "sleep", "found", "bike_x", "bike_y", "win_x", "win_y", "facing", "diving", "slow",
        "waiting", "outside", "fuel", "fuel_up", "fuel_part", "minute", "hour", "ticks_left", "minutes_left" } do
        t[#t + 1] = get(n)
    end
    local s = 0
    local town = pinesy.ram_read(0x40000 + 24 * 0x2000, 0x4000)
    for i = 1, #town, 64 do
        local b = { town:byte(i, i + 63) }
        for j = 1, 64 do s = (s * 31 + b[j]) & 0xffffffff end
    end
    for i = 0, 3 do t[#t + 1] = s >> 8 * i & 255 end
    local v, h = at.vehicles & 0xffff, at.houses & 0xffff
    for i = 0, 59 do t[#t + 1] = mem:read_u8(v + i) end
    for i = 0, 149 do t[#t + 1] = mem:read_u8(h + i) end
    return string.char(table.unpack(t))
end

local names = { x = "bike_x", y = "bike_y" }
local function finish()
    if stopped then return end
    stopped = true
    out:close()
    print(string.format("harness: END ticks %d shown %d missed %d%s", tick, word("shown"), word("missed"),
        get("sixty") == 1 and " at 60 Hz" or ""))
    m:exit()
end

-- `tick` is in bank 16. The same address of another bank is something else.
local t_at = at.tick & 0xffff
local t_code
tick_tap = mem:install_read_tap(t_at, t_at, "tick", function()
    if stopped or cpu.state["PC"].value ~= t_at then return end
    t_code = t_code or pinesy.ram_read(0x40000 + 32 * 0x2000 + (t_at - 0xc000), 8)
    for i = 1, 8 do
        if i > 1 and mem:read_u8(t_at + i - 1) ~= t_code:byte(i) then return end
    end
    if tick == #keys then finish() return end
    for _, p in ipairs(pokes[tick] or {}) do mem:write_u8(at[names[p[1]] or p[1]] & 0xffff, p[2]) end
    if os.getenv("BIKER_WORST") then
        -- all vehicles are in the window
        local v = at.vehicles & 0xffff
        for i = 0, 19 do
            mem:write_u8(v + 3 * i, get("win_x") + i % 5 * 3)
            mem:write_u8(v + 3 * i + 1, get("win_y") + (i // 5) * 4 + 1)
            mem:write_u8(v + 3 * i + 2, mem:read_u8(v + 3 * i + 2) & 0x3f)
        end
        mem:write_u8(at.sleep & 0xffff, 40)
    end
    out:write(state())
    out:write(string.pack("<d", m.time:as_double()))
    down = keys:byte(tick + 1)
    for _, w in ipairs(snaps[tick] or {}) do table.insert(waiting_snaps, m.time:as_double() + w) end
    if layers[tick] then pinesy.layer2("tick" .. tick) end
    tick = tick + 1
end)

-- The menu starts, and later the first game: the seed goes in there.
local menu_at, town_at = at.menu & 0xffff, at.new_town & 0xffff
menu_tap = mem:install_read_tap(menu_at, menu_at, "menu", function()
    if cpu.state["PC"].value == menu_at and not in_menu and m.time:as_double() > 7.5 then
        in_menu = m.time:as_double() + tonumber(os.getenv("BIKER_HOLD") or "0")
        print("harness: the menu at " .. m.time:as_double())
    end
end)
town_tap = mem:install_read_tap(town_at, town_at, "town", function()
    if started or not in_menu or cpu.state["PC"].value ~= town_at or get("controls") ~= control then return end
    started = true
    local s = tonumber(os.getenv("BIKER_SEED") or "1")
    mem:write_u8(at.seed & 0xffff, s & 255)
    mem:write_u8((at.seed & 0xffff) + 1, s >> 8)
end)

local fr = os.getenv("BIKER_FRAMES") and assert(io.open(os.getenv("BIKER_FRAMES"), "w"))
local snd = os.getenv("BIKER_SOUND") and assert(io.open(os.getenv("BIKER_SOUND"), "w"))
if fr then
    local a = at.shown & 0xffff
    shown_tap = mem:install_write_tap(a, a, "shown", function()
        fr:write(string.format("%d %.6f %d\n", tick, m.time:as_double(), word("missed")))
        fr:flush()
    end)
end
if snd then
    local level = 0
    speaker_tap = ports:install_write_tap(0x00fe, 0xfffe, "speaker", function(a, v)
        if a & 1 == 0 and started and (v & 16) ~= level then
            level = v & 16
            snd:write(string.format("%d %.7f\n", tick, m.time:as_double()))
            snd:flush()
        end
    end)
end
frame_note = emu.add_machine_frame_notifier(function()
    for i, t in ipairs(waiting_snaps) do
        if m.time:as_double() >= t then
            m.video:snapshot()
            table.remove(waiting_snaps, i)
            break
        end
    end
end)

if os.getenv("BIKER_60") then
    local set = false
    hz_note = emu.add_machine_frame_notifier(function()
        if set or m.time:as_double() < 7.2 then return end
        set = true
        local was = ports:read_u8(0x243b)
        ports:write_u8(0x243b, 5)
        ports:write_u8(0x253b, ports:read_u8(0x253b) | 4)
        ports:write_u8(0x243b, was)
    end)
end

if os.getenv("BIKER_SPRITES") then
    local f = assert(io.open(os.getenv("BIKER_SPRITES"), "w"))
    local bytes, slot, pats, sent = {}, 0, {}
    select_tap = ports:install_write_tap(0x303b, 0x303b, "select", function(a, v)
        if not in_menu then
            slot = v
            return
        end
        if sent and #bytes > 0 then f:write(sent .. table.concat(bytes, ",") .. "\n") end
        sent = nil
        if started then
            local st = {}
            for _, n in ipairs { "win_x", "win_y", "bike_x", "bike_y", "bike_pic", "bike_set", "diving", "arriving" } do
                st[#st + 1] = get(n)
            end
            for i = 0, 59 do st[#st + 1] = mem:read_u8((at.vehicles & 0xffff) + i) end
            sent = "S " .. tick .. " " .. table.concat(st, ",") .. " "
        end
        bytes = {}
        slot = v
    end)
    attribute_tap = ports:install_write_tap(0x0057, 0xff57, "attributes", function(a, v)
        if a & 0xff == 0x57 and started then bytes[#bytes + 1] = v end
    end)
    pattern_tap = ports:install_write_tap(0x005b, 0xff5b, "patterns", function(a, v)
        if a & 0xff ~= 0x5b then return end
        pats[slot] = pats[slot] or {}
        table.insert(pats[slot], v)
    end)
    end_note = emu.add_machine_stop_notifier(function()
        for n, b in pairs(pats) do f:write("P " .. n .. " " .. table.concat(b, ",") .. "\n") end
        f:close()
    end)
end
