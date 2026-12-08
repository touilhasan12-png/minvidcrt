local skit = dofile(minetest.get_modpath("minvid_skit").."/generated_skit.lua")
local actors_mod = dofile(minetest.get_modpath("minvid_skit").."/actors.lua")
local recorder = dofile(minetest.get_modpath("minvid_skit").."/recorder.lua")
local safety = dofile(minetest.get_modpath("minvid_skit").."/safety.lua")
local events = dofile(minetest.get_modpath("minvid_skit").."/events.lua")
local camera = dofile(minetest.get_modpath("minvid_skit").."/camera.lua")
local actors, started, elapsed, next_event = {}, false, 0, 1
local function node(name) return minetest.registered_nodes[name] and name or "air" end
local wood=node("mcl_core:wood") ~= "air" and "mcl_core:wood" or (node("default:wood") ~= "air" and "default:wood" or "air")
local plank=node("mcl_core:wood") ~= "air" and "mcl_core:wood" or wood
local function build_stage()
  for x=-2,2 do for z=-2,2 do minetest.set_node({x=x,y=0,z=z},{name=plank}) end end
  for x=-2,2 do for y=1,3 do minetest.set_node({x=x,y=y,z=-3},{name=plank}) end end
end
minetest.register_on_mods_loaded(function() safety.assert_safe(skit.actors or {}) end)
minetest.after(0.4, function()
  build_stage(); camera.write_camera(skit.camera); recorder.marker()
  for _,a in ipairs(skit.actors or {}) do actors[a.id]=actors_mod.spawn(a.type,a.id,a.pos,a.yaw) end
  started=true
end)
minetest.register_globalstep(function(dtime)
  if not started then return end
  elapsed = elapsed + dtime
  while (skit.events or {})[next_event] and elapsed >= skit.events[next_event].time do
    events.apply(skit.events[next_event], actors, {})
    next_event = next_event + 1
  end
  -- keep actors deterministic and physical=false every tick
  for _,a in ipairs(skit.actors or {}) do
    local obj=actors[a.id]
    if obj then obj:set_acceleration({x=0,y=0,z=0}); obj:set_velocity({x=0,y=0,z=0}); obj:set_armor_groups({immortal=1}) end
  end
  recorder.record(elapsed, actors, {})
  if elapsed > (skit.duration or 10.9) + .2 then minetest.request_shutdown("minvid skit complete", false, 0) end
end)
