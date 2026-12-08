local M = {}
local function tex(c) return "minvid_pixel.png^[colorize:"..c..":175" end
minetest.register_entity("minvid_skit:villager", {initial_properties={physical=false,collide_with_objects=false,visual="cube",textures={tex("#8b5a2b"),tex("#8b5a2b"),tex("#b9824b"),tex("#b9824b"),tex("#7b4f35"),tex("#7b4f35")},visual_size={x=.75,y=1.8,z=.38},pointable=false}})
minetest.register_entity("minvid_skit:chicken", {initial_properties={physical=false,collide_with_objects=false,visual="cube",textures={tex("#fff"),tex("#fff"),tex("#eee"),tex("#eee"),tex("#fc3"),tex("#fc3")},visual_size={x=.45,y=.45,z=.45},pointable=false}})
minetest.register_entity("minvid_skit:tnt", {initial_properties={physical=false,collide_with_objects=false,visual="cube",textures={tex("#d71919"),tex("#d71919"),tex("#d71919"),tex("#d71919"),tex("#fff"),tex("#fff")},visual_size={x=1,y=1,z=1},pointable=false}})
local official={villager="mobs_mc:villager",chicken="mobs_mc:chicken"}
function M.spawn(kind,id,pos,yaw)
  local name=official[kind]
  if not name or not minetest.registered_entities[name] then name="minvid_skit:"..(kind or "villager") end
  if not minetest.registered_entities[name] then name="minvid_skit:villager" end
  local obj=minetest.add_entity({x=pos[1],y=pos[2],z=pos[3]},name)
  if not obj then error("add_entity failed for "..tostring(id)) end
  obj:set_yaw(math.rad(yaw or 0)); obj:set_properties({physical=false,collide_with_objects=false,nametag="",pointable=false})
  return obj
end
return M
