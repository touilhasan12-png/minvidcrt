local P=minetest.get_modpath("minvid_skit")
local skit=dofile(P.."/generated_skit.lua")
local A=dofile(P.."/actors.lua"); local R=dofile(P.."/recorder.lua")
local S=dofile(P.."/safety.lua"); local E=dofile(P.."/events.lua"); local C=dofile(P.."/camera.lua")
local actors,started,elapsed,next_event,state={},false,0,1,{}
local function choose(names) for _,n in ipairs(names) do if minetest.registered_nodes[n] then return n end end return "air" end
local plank=choose({"mcl_core:wood","mcl_core:oakwood","default:wood"});local grass=choose({"mcl_core:dirt_with_grass","default:dirt_with_grass"})
local function build_stage()
 for x=-8,8 do for z=-8,8 do minetest.set_node({x=x,y=-1,z=z},{name=grass}) end end
 for x=-2,2 do for z=-2,2 do minetest.set_node({x=x,y=0,z=z},{name=plank}) end end
 for x=-2,2 do for y=1,3 do minetest.set_node({x=x,y=y,z=-3},{name=plank}) end end
end
minetest.register_on_joinplayer(function(player)
 player:set_properties({visual_size={x=0,y=0}});player:hud_set_flags({hotbar=false,healthbar=false,crosshair=false,wielditem=false,breathbar=false,minimap=false,basic_debug=false,chat=false})
 player:set_pos({x=0,y=2.4,z=6.5});player:set_look_horizontal(math.pi);player:set_look_vertical(-0.12)
end)
minetest.register_on_mods_loaded(function() S.assert_safe(skit.actors or {}) end)
minetest.after(.6,function()
 build_stage();C.write_camera(skit.camera);R.marker()
 for _,a in ipairs(skit.actors or {}) do actors[a.id]=A.spawn(a.type,a.id,a.pos,a.yaw) end
 started=true
end)
minetest.register_globalstep(function(dt)
 if not started then return end
 elapsed=elapsed+dt
 while (skit.events or {})[next_event] and elapsed >= skit.events[next_event].time do E.apply(skit.events[next_event],actors,state,elapsed);next_event=next_event+1 end
 E.update(elapsed,actors,state)
 for _,a in ipairs(skit.actors or {}) do local o=actors[a.id];if o then o:set_velocity({x=0,y=0,z=0});o:set_acceleration({x=0,y=0,z=0});o:set_properties({physical=false,collide_with_objects=false}) end end
 R.record(elapsed,actors,state)
 if elapsed>(skit.duration or 10.9)+.2 then minetest.request_shutdown("minvid complete",false,0) end
end)
