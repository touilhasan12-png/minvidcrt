local M = {}
function M.write_camera(cam)
  local f=io.open(minetest.get_worldpath().."/minvid_camera.json","w")
  if f then f:write(minetest.write_json(cam or {})); f:close() end
end
return M
