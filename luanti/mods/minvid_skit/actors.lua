local M = {}
local function tex(color) return "minvid_pixel.png^[colorize:"..color..":170" end
minetest.register_entity("minvid_skit:villager", {initial_properties={physical=false, collide_with_objects=false, visual="cube", textures={tex("#8b5a2b"),tex("#8b5a2b"),tex("#b9824b"),tex("#b9824b"),tex("#7b4f35"),tex("#7b4f35")}, visual_size={x=.75,y=1.8,z=.38}, pointable=false}})
minetest.register_entity("minvid_skit:chicken", {initial_properties={physical=false, collide_with_objects=false, visual="cube", textures={tex("#ffffff"),tex("#ffffff"),tex("#eeeeee"),tex("#eeeeee"),tex("#ffcc33"),tex("#ffcc33")}, visual_size={x=.45,y=.45,z=.45}, pointable=false}})
minetest.register_entity("minvid_skit:tnt", {initial_properties={physical=false, collide_with_objects=false, visual="cube", textures={tex("#e21b1b"),tex("#e21b1b"),tex("#e21b1b"),tex("#e21b1b"),tex("#ffffff"),tex("#ffffff")}, visual_size={x=1,y=1,z=1}, pointable=false}})
function M.spawn(kind, id, pos, yaw)
  local name="minvid_skit:"..(kind or "villager"); if not minetest.registered_entities[name] then name="minvid_skit:villager" end
  local obj=minetest.add_entity({x=pos[1],y=pos[2],z=pos[3]}, name); if obj then obj:set_yaw(math.rad(yaw or 0)); obj:set_properties({nametag=id or kind, nametag_color="#ffffff"}) end
  return obj
end
return M
