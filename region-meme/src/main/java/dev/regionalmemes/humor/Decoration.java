package dev.regionalmemes.humor;

import com.google.gson.JsonObject;
import com.mojang.logging.LogUtils;
import java.util.ArrayList;
import java.util.List;
import java.util.HashMap;
import java.util.Map;
import java.util.function.Function;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Vec3i;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

record Decoration(List<Identifier> regions, List<Region.Tier> tiers, boolean daily, Kind kind,
                  Predicate<BlockState> from, Predicate<BlockState> ground, Block block, Block rim,
                  Identifier template, Identifier fallbackTemplate, boolean edge, BlockPos offset,
                  int depth, int interval, int jitter, int width, double chance, boolean protectPlaced, boolean plazaCross,
                  VillageDecorator special) {
    private static final int UPDATE = Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE;
    enum Kind { REPLACE, ROAD_BLOCK, ROAD_TEMPLATE, ROAD_PIT, RANDOM_BLOCK, TEMPLATE, WALL_REPLACE, WALL_ATTACHMENT, SPECIAL }
    private record EdgeSite(BlockPos origin, List<BlockPos> foundation) {}
    private static final Map<Identifier, Function<RuleJson, VillageDecorator>> SPECIALS = new HashMap<>();

    interface VillageDecorator {
        boolean place(ServerLevel level, Village village, Identifier rule);
    }

    static void registerSpecial(Identifier id, Function<RuleJson, VillageDecorator> factory) {
        if (SPECIALS.putIfAbsent(id, factory) != null) throw new IllegalArgumentException("Duplicate decorator " + id);
    }

    static List<Decoration> readSteps(JsonObject value) {
        var json = new RuleJson(value);
        var steps = json.has("steps") ? json.objects("steps") : List.of(json);
        return steps.stream().map(Decoration::read).toList();
    }

    private static Decoration read(RuleJson json) {
        var kind = json.choice("type", "", Kind.class);
        var from = switch (kind) {
            case REPLACE, WALL_REPLACE, WALL_ATTACHMENT -> Meme.blocks(json, "from");
            case ROAD_BLOCK, ROAD_TEMPLATE, ROAD_PIT -> json.has("roads") ? Meme.blocks(json, "roads")
                    : (Predicate<BlockState>) state -> state.is(Blocks.DIRT_PATH);
            default -> (Predicate<BlockState>) state -> true;
        };
        var block = switch (kind) {
            case REPLACE, RANDOM_BLOCK, ROAD_BLOCK, WALL_REPLACE, WALL_ATTACHMENT -> Meme.block(json.id("block"));
            default -> Blocks.AIR;
        };
        var template = kind == Kind.TEMPLATE || kind == Kind.ROAD_TEMPLATE ? json.id("template") : null;
        Predicate<BlockState> ground = json.has("ground") ? Meme.blocks(json, "ground") : state -> true;
        VillageDecorator special = null;
        if (kind == Kind.SPECIAL) {
            var id = json.id("special");
            var factory = SPECIALS.get(id);
            if (factory == null) throw new IllegalArgumentException("Unregistered decorator " + id);
            special = factory.apply(json);
        }
        int interval = json.integer("interval", 12, 1, 128);
        return new Decoration(json.ids("regions"), json.list("tiers", raw ->
                Region.Tier.CODEC.parse(com.mojang.serialization.JsonOps.INSTANCE, raw).getOrThrow()),
                json.flag("daily"), kind, from, ground, block, json.has("rim") ? Meme.block(json.id("rim")) : null,
                template, template != null && json.has("fallback_template") ? json.id("fallback_template") : null,
                kind == Kind.TEMPLATE && json.flag("edge"), Meme.offset(json),
                json.integer("depth", kind == Kind.ROAD_PIT ? 3 : 0,
                        kind == Kind.ROAD_PIT ? 1 : 0, 64),
                interval, json.integer("jitter", 0, 0, Math.min(8, interval - 1)), json.integer("width", 1, 1, 4),
                json.number("chance", kind == Kind.RANDOM_BLOCK ? .01 : 1, 0, 1),
                json.flag("protect_placed"), json.flag("plaza_cross"), special);
    }

    static boolean loaded(ServerLevel level, BlockPos pos) {
        return level.isInWorldBounds(pos) && loaded(level, ChunkPos.containing(pos));
    }

    static boolean loaded(ServerLevel level, ChunkPos pos) {
        return level.getChunkSource().getChunkNow(pos.x(), pos.z()) != null;
    }

    static void apply(ServerLevel level, Village village) {
        for (var entry : HumorData.decorations.entrySet()) {
            var id = entry.getKey();
            if (!Humor.enabled(id)) continue;
            var steps = entry.getValue();
            for (int i = 0; i < steps.size(); i++) {
                var decoration = steps.get(i);
                if ((!decoration.regions.isEmpty() && !decoration.regions.contains(village.region()))
                        || (!decoration.tiers.isEmpty() && !decoration.tiers.contains(village.tier()))) continue;
                decoration.apply(level, village, id, i);
            }
        }
    }

    private void apply(ServerLevel level, Village village, Identifier id, int index) {
        var key = Identifier.fromNamespaceAndPath(id.getNamespace(),
                "decoration/" + id.getPath() + (index == 0 ? "" : "/" + index));
        var state = village.state(key);
        var day = MemeEvents.day(level);
        var done = state.getCompoundOrEmpty("chunks");
        if (daily && state.getLongOr("day", Long.MIN_VALUE) != day) {
            done = new net.minecraft.nbt.CompoundTag();
            state.putLong("day", day);
            state.remove("placed");
        }
        if (special != null) {
            if (!state.getBooleanOr("placed", false) && special.place(level, village, id)) {
                state.putBoolean("placed", true);
                village.setState(key, state);
            }
            return;
        }
        var asset = template == null ? null : level.getStructureTemplateManager().get(template).orElse(null);
        if (asset == null && fallbackTemplate != null) asset = level.getStructureTemplateManager().get(fallbackTemplate).orElse(null);
        if (template != null && asset == null) {
            if (!state.getBooleanOr("missing_template", false)) {
                LogUtils.getLogger().warn("Missing structure template {} for {}", template, id);
                state.putBoolean("missing_template", true);
                village.setState(key, state);
            }
            return;
        }
        if (edge) {
            if (state.contains("origin") || (level.getGameTime() / 20 + village.id().hashCode()) % 5 != 0) return;
            var site = edgeSite(level, village, asset);
            if (site != null && place(level, asset, site.origin, Villages.random(level, village.id(), id.hashCode()))) {
                var origin = site.origin;
                for (var pos : site.foundation) level.setBlock(pos, Blocks.COBBLESTONE.defaultBlockState(), UPDATE);
                state.putLong("origin", origin.asLong());
                var size = asset.getSize();
                state.putLong("size", BlockPos.asLong(size.getX(), size.getY(), size.getZ()));
                village.setState(key, state);
            }
            return;
        }
        var bounds = village.bounds();
        var chunks = kind == Kind.TEMPLATE ? java.util.stream.Stream.of(ChunkPos.containing(village.center().offset(offset)))
                : bounds.intersectingChunks();
        int budget = 2;
        boolean changed = false;
        try (var candidates = chunks) {
            for (var iterator = candidates.iterator(); iterator.hasNext() && budget > 0; ) {
                var chunk = iterator.next();
                var chunkKey = Long.toString(chunk.pack());
                if (done.getBooleanOr(chunkKey, false) || !loaded(level, chunk)) continue;
                if (!decorate(level, village, id, chunk, asset, daily ? day : 0)) continue;
                done.putBoolean(chunkKey, true);
                budget--;
                changed = true;
            }
        }
        if (changed) {
            state.remove("missing_template");
            state.put("chunks", done);
            village.setState(key, state);
        }
    }

    private EdgeSite edgeSite(ServerLevel level, Village village, StructureTemplate asset) {
        var bounds = village.bounds();
        var size = asset.getSize();
        var center = village.center();
        for (var side : List.of(Direction.SOUTH, Direction.EAST, Direction.WEST, Direction.NORTH)) {
            for (int step : new int[] {0, -12, 12}) {
                int x = switch (side) {
                    case EAST -> bounds.maxX() + 3;
                    case WEST -> bounds.minX() - size.getX() - 2;
                    default -> center.getX() - size.getX() / 2 + step;
                };
                int z = switch (side) {
                    case SOUTH -> bounds.maxZ() + 3;
                    case NORTH -> bounds.minZ() - size.getZ() - 2;
                    default -> center.getZ() - size.getZ() / 2 + step;
                };
                var middle = new BlockPos(x + size.getX() / 2, center.getY(), z + size.getZ() / 2).offset(offset);
                if (!loaded(level, middle)) continue;
                int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, middle.getX(), middle.getZ());
                var base = new BlockPos(x + offset.getX(), y + offset.getY(), z + offset.getZ());
                if (!placeable(level, asset, base)) continue;
                var site = clearGround(level, base, size);
                if (site != null && placeable(level, asset, site.origin)) return site;
            }
        }
        return null;
    }

    private static EdgeSite clearGround(ServerLevel level, BlockPos base, Vec3i size) {
        var floorColumns = new ArrayList<BlockPos>();
        int lowest = base.getY() + 2;
        int highest = base.getY() - 2;
        for (var column : BlockPos.betweenClosed(base, base.offset(size.getX() - 1, 0, size.getZ() - 1))) {
            int ground = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, column.getX(), column.getZ());
            int surface = level.getHeight(Heightmap.Types.WORLD_SURFACE, column.getX(), column.getZ());
            if (Math.abs(ground - base.getY()) > 2 || surface - ground > 2) return null;
            var floor = column.atY(ground - 1);
            var state = level.getBlockState(floor);
            if (!state.is(BlockTags.DIRT) && !state.is(Blocks.SAND) && !state.is(Blocks.GRAVEL) && !state.is(Blocks.STONE)
                    && !state.is(Blocks.SNOW_BLOCK) && !state.is(Blocks.GRASS_BLOCK)) return null;
            for (int y = ground; y < surface; y++) {
                var cover = level.getBlockState(column.atY(y));
                if (!cover.is(Blocks.SHORT_GRASS) && !cover.is(Blocks.TALL_GRASS) && !cover.is(Blocks.FERN)
                        && !cover.is(Blocks.LARGE_FERN) && !cover.is(Blocks.SNOW)) return null;
            }
            floorColumns.add(floor);
            lowest = Math.min(lowest, ground);
            highest = Math.max(highest, ground);
            if (highest - lowest > 2) return null;
        }
        var origin = base.atY(highest);
        var end = origin.offset(size.getX(), size.getY(), size.getZ());
        if (!level.getEntitiesOfClass(ServerPlayer.class, new AABB(Vec3.atLowerCornerOf(origin), Vec3.atLowerCornerOf(end)))
                .isEmpty()) return null;
        var foundation = new ArrayList<BlockPos>();
        for (var floor : floorColumns) {
            for (int y = floor.getY() + 1; y < highest; y++) foundation.add(floor.atY(y));
        }
        return new EdgeSite(origin, foundation);
    }

    private boolean decorate(ServerLevel level, Village village, Identifier id, ChunkPos chunk, StructureTemplate asset, long day) {
        var random = Villages.random(level, village.id(), id.hashCode() ^ chunk.pack() ^ (day * 0x9E3779B97F4A7C15L));
        if (kind == Kind.TEMPLATE) {
            var origin = village.center().offset(offset);
            return placeable(level, asset, origin) && place(level, asset, origin, random);
        }
        var bounds = village.bounds();
        int minX = Math.max(chunk.getMinBlockX(), bounds.minX());
        int maxX = Math.min(chunk.getMaxBlockX(), bounds.maxX());
        int minZ = Math.max(chunk.getMinBlockZ(), bounds.minZ());
        int maxZ = Math.min(chunk.getMaxBlockZ(), bounds.maxZ());
        List<BlockPos> anchors = new ArrayList<>();
        var wallSpots = new ArrayList<WallSpot>();
        var roadRandom = Villages.random(level, village.id(), id.hashCode() ^ day);
        boolean customSpacing = rim != null || jitter != 0;
        long seed = customSpacing ? roadRandom.nextLong() : 0;
        int phase = customSpacing ? Math.floorMod(seed, interval) : roadRandom.nextInt(interval);
        for (int x = minX; x <= maxX; x++) {
            for (int z = minZ; z <= maxZ; z++) {
                int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z) - 1;
                var surface = new BlockPos(x, y, z);
                if (!loaded(level, surface)) continue;
                if (kind == Kind.REPLACE) {
                    for (int dy = 0; dy <= depth; dy++) {
                        var pos = surface.below(dy);
                        if (loaded(level, pos) && from.test(level.getBlockState(pos))
                                && !level.getBlockState(pos).hasBlockEntity() && random.nextDouble() < chance
                                && (!protectPlaced || !WorldHumor.protectedBlock(level, pos))) {
                            level.setBlock(pos, block.defaultBlockState(), UPDATE);
                        }
                    }
                } else if (kind == Kind.WALL_REPLACE || kind == Kind.WALL_ATTACHMENT) {
                    int top = kind == Kind.WALL_ATTACHMENT ? y : y - 1;
                    for (int wallY = Math.max(bounds.minY(), y - depth); wallY <= Math.min(top, bounds.maxY()); wallY++) {
                        var wall = surface.atY(wallY);
                        if (!from.test(level.getBlockState(wall)) || random.nextDouble() >= chance
                                || protectPlaced && WorldHumor.protectedBlock(level, wall)) continue;
                        for (var facing : Direction.Plane.HORIZONTAL) {
                            if (wallSpot(level, village, wall, facing)) {
                                wallSpots.add(new WallSpot(wall, facing));
                                break;
                            }
                        }
                    }
                } else if (kind == Kind.RANDOM_BLOCK) {
                    var target = surface.above().offset(offset);
                    if (random.nextDouble() < chance && level.isInWorldBounds(target)) anchors.add(target);
                } else if (from.test(level.getBlockState(surface)) && roadInterval(level, village, surface, phase, seed)
                        && random.nextDouble() < chance) {
                    var target = kind == Kind.ROAD_PIT ? surface.offset(offset) : surface.above().offset(offset);
                    if (level.isInWorldBounds(target)) anchors.add(target);
                }
            }
        }
        if (kind == Kind.WALL_REPLACE) {
            wallSpots.forEach(spot -> level.setBlock(spot.wall(), block.defaultBlockState(), UPDATE));
        } else if (kind == Kind.WALL_ATTACHMENT && !wallSpots.isEmpty()) {
            var spot = wallSpots.get(random.nextInt(wallSpots.size()));
            var pos = spot.wall().relative(spot.facing());
            var state = block.defaultBlockState().trySetValue(BlockStateProperties.HORIZONTAL_FACING, spot.facing());
            if (state.canSurvive(level, pos)) level.setBlock(pos, state, UPDATE);
        }
        if (kind == Kind.ROAD_TEMPLATE) {
            if (anchors.stream().anyMatch(pos -> !placeable(level, asset, pos))) return false;
            for (var pos : anchors) place(level, asset, pos, random);
        } else {
            if (anchors.stream().anyMatch(pos -> !loaded(level, pos) || kind == Kind.ROAD_PIT && rim != null
                    && (!loaded(level, pos.offset(-1, 0, -1)) || !loaded(level, pos.offset(1, 0, -1))
                        || !loaded(level, pos.offset(-1, 0, 1)) || !loaded(level, pos.offset(1, 0, 1))))) return false;
            for (var pos : anchors) {
                if ((kind == Kind.ROAD_BLOCK || kind == Kind.RANDOM_BLOCK) && level.isEmptyBlock(pos)
                        && ground.test(level.getBlockState(pos.below()))) {
                    level.setBlock(pos, block.defaultBlockState(), UPDATE);
                } else if (kind == Kind.ROAD_PIT && (rim == null || rimmedPit(level, village, pos))) {
                    for (int dy = 0; dy < depth; dy++) {
                        var below = pos.below(dy);
                        if (loaded(level, below) && !level.getBlockState(below).hasBlockEntity()) {
                            level.setBlock(below, Blocks.AIR.defaultBlockState(), UPDATE);
                        }
                    }
                }
            }
        }
        return true;
    }

    private boolean roadInterval(ServerLevel level, Village village, BlockPos pos, int phase, long seed) {
        boolean east = onRoad(level, pos.east()) || onRoad(level, pos.west());
        boolean south = onRoad(level, pos.south()) || onRoad(level, pos.north());
        return (east && intervalAt(pos.getX() + phase, seed) && (rim == null || centered(level, village, pos, Direction.NORTH)))
                || (south && intervalAt(pos.getZ() + phase, ~seed) && (rim == null || centered(level, village, pos, Direction.WEST)));
    }

    private boolean intervalAt(int coordinate, long seed) {
        int cell = Math.floorDiv(coordinate, interval);
        int shift = jitter == 0 ? 0 : net.minecraft.util.RandomSource.create(seed ^ cell * 0x9E3779B97F4A7C15L).nextInt(jitter + 1);
        return Math.floorMod(coordinate, interval) == shift;
    }

    private boolean centered(ServerLevel level, Village village, BlockPos pos, Direction negative) {
        int left = 0;
        int right = 0;
        while (left < 6 && onRoad(level, pos.relative(negative, left + 1))) left++;
        while (right < 6 && onRoad(level, pos.relative(negative.getOpposite(), right + 1))) right++;
        if (left == 6 && right == 6) {
            var center = village.center();
            return plazaCross && (negative == Direction.NORTH ? pos.getZ() == center.getZ() : pos.getX() == center.getX());
        }
        return right - left >= 0 && right - left <= 1;
    }

    private boolean rimmedPit(ServerLevel level, Village village, BlockPos pos) {
        for (int dy = 0; dy < depth; dy++) {
            var below = pos.below(dy);
            if (!loaded(level, below)) return false;
            var state = level.getBlockState(below);
            if (!WorldHumor.terrain(state) && (state.hasBlockEntity() || !from.test(state))) return false;
        }
        var ring = BlockPos.betweenClosedStream(pos.offset(-1, 0, -1), pos.offset(1, 0, 1))
                .filter(candidate -> !candidate.equals(pos)).map(BlockPos::immutable).toList();
        for (var side : ring) {
            var state = level.getBlockState(side);
            if (!village.contains(side, 0) || !level.isEmptyBlock(side.above())
                    || (!WorldHumor.terrain(state) && !from.test(state) && !WorldHumor.pavement(state))) return false;
        }
        ring.forEach(side -> level.setBlock(side, rim.defaultBlockState(), UPDATE));
        return true;
    }

    private record WallSpot(BlockPos wall, Direction facing) {}

    private boolean wallSpot(ServerLevel level, Village village, BlockPos wall, Direction facing) {
        if (!sturdy(level, wall.below(), Direction.UP)
                || kind == Kind.WALL_REPLACE && !sturdy(level, wall.above(), Direction.DOWN)) return false;
        for (int i = 0; i < width; i++) {
            var support = wall.relative(facing.getCounterClockWise(), i);
            var front = support.relative(facing);
            if (!village.contains(front, 0) || !loaded(level, front) || !loaded(level, support) || !level.isEmptyBlock(front)
                    || !sturdy(level, support, facing)) return false;
            if (kind == Kind.WALL_ATTACHMENT && !sturdy(level, front.below(), Direction.UP)) return false;
        }
        return true;
    }

    private static boolean sturdy(ServerLevel level, BlockPos pos, Direction side) {
        return level.getBlockState(pos).isFaceSturdy(level, pos, side);
    }

    private boolean onRoad(ServerLevel level, BlockPos pos) {
        for (int y = -1; y <= 1; y++) {
            var candidate = pos.offset(0, y, 0);
            if (loaded(level, candidate) && from.test(level.getBlockState(candidate))) return true;
        }
        return false;
    }

    private static boolean placeable(ServerLevel level, StructureTemplate template, BlockPos origin) {
        var bounds = template.getBoundingBox(new StructurePlaceSettings(), origin).inflatedBy(1);
        return loaded(level, origin) && bounds.minY() >= level.getMinY() && bounds.maxY() < level.getMaxY()
                && bounds.intersectingChunks().allMatch(chunk -> loaded(level, chunk));
    }

    private static boolean place(ServerLevel level, StructureTemplate template, BlockPos origin, net.minecraft.util.RandomSource random) {
        return template.placeInWorld(level, origin, origin, new StructurePlaceSettings().setIgnoreEntities(true)
                .setKnownShape(true), random, UPDATE);
    }
}
