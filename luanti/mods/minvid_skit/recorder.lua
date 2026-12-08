local M = {}
M.rows = {}
M.root = minetest.get_worldpath() .. "/minvid_motion.jsonl"
function M.record(t, actors, events)
  local row = {t=t, actors={}, events=events or {}}
  for id,obj in pairs(actors) do
    if obj and obj:get_pos() then
      row.actors[id] = {pos=obj:get_pos(), yaw=obj:get_yaw() or 0}
    end
  end
  local f = io.open(M.root, "a"); if f then f:write(minetest.write_json(row), "\n"); f:close() end
end
function M.marker()
  local f=io.open(minetest.get_worldpath().."/skit_t0","w"); if f then f:write(os.time()); f:close() end
end
return M
