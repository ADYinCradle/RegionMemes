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
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

record Decoration(List<Identifier> regions, List<Region.Tier> tiers, boolean daily, Kind kind,
                  Predicate<BlockState> from, Predicate<BlockState> ground, Block block, Identifier template, BlockPos offset,
                  int depth, int interval, double chance, VillageDecorator special) {
    private static final int UPDATE = Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE;
    enum Kind { REPLACE, ROAD_BLOCK, ROAD_TEMPLATE, ROAD_PIT, RANDOM_BLOCK, TEMPLATE, SPECIAL }
    private static final Map<Identifier, Function<RuleJson, VillageDecorator>> SPECIALS = new HashMap<>();

    interface VillageDecorator {
        boolean place(ServerLevel level, Village village, Identifier rule);
    }

    static void registerSpecial(Identifier id, Function<RuleJson, VillageDecorator> factory) {
        if (SPECIALS.putIfAbsent(id, factory) != null) throw new IllegalArgumentException("Duplicate decorator " + id);
    }

    static Decoration read(JsonObject value) {
        var json = new RuleJson(value);
        var kind = json.choice("type", "", Kind.class);
        var from = switch (kind) {
            case REPLACE -> Meme.blocks(json, "from");
            case ROAD_BLOCK, ROAD_TEMPLATE, ROAD_PIT -> json.has("roads") ? Meme.blocks(json, "roads")
                    : (Predicate<BlockState>) state -> state.is(Blocks.DIRT_PATH);
            default -> (Predicate<BlockState>) state -> true;
        };
        var block = switch (kind) {
            case REPLACE, RANDOM_BLOCK, ROAD_BLOCK -> Meme.block(json.id("block"));
            default -> Blocks.AIR;
        };
        var template = kind == Kind.TEMPLATE || kind == Kind.ROAD_TEMPLATE ? json.id("template") : null;
        VillageDecorator special = null;
        if (kind == Kind.SPECIAL) {
            var id = json.id("special");
            var factory = SPECIALS.get(id);
            if (factory == null) throw new IllegalArgumentException("Unregistered decorator " + id);
            special = factory.apply(json);
        }
        return new Decoration(json.ids("regions"), json.list("tiers", raw ->
                Region.Tier.CODEC.parse(com.mojang.serialization.JsonOps.INSTANCE, raw).getOrThrow()),
                json.flag("daily"), kind, from, json.has("ground") ? Meme.blocks(json, "ground") : state -> true,
                block, template, Meme.offset(json),
                json.integer("depth", kind == Kind.ROAD_PIT ? 3 : 0, kind == Kind.ROAD_PIT ? 1 : 0, 64),
                json.integer("interval", 12, 1, 128), json.number("chance", kind == Kind.RANDOM_BLOCK ? .01 : 1, 0, 1), special);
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
            var decoration = entry.getValue();
            if (!Humor.enabled(id) || (!decoration.regions.isEmpty() && !decoration.regions.contains(village.region()))
                    || (!decoration.tiers.isEmpty() && !decoration.tiers.contains(village.tier()))) continue;
            decoration.apply(level, village, id);
        }
    }

    private void apply(ServerLevel level, Village village, Identifier id) {
        var key = id.withPrefix("decoration/");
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
        if (template != null && asset == null) {
            if (!state.getBooleanOr("missing_template", false)) {
                LogUtils.getLogger().warn("Missing structure template {} for {}", template, id);
                state.putBoolean("missing_template", true);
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
        int phase = Villages.random(level, village.id(), id.hashCode() ^ day).nextInt(interval);
        for (int x = minX; x <= maxX; x++) {
            for (int z = minZ; z <= maxZ; z++) {
                int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z) - 1;
                var surface = new BlockPos(x, y, z);
                if (!loaded(level, surface)) continue;
                if (kind == Kind.REPLACE) {
                    for (int dy = 0; dy <= depth; dy++) {
                        var pos = surface.below(dy);
                        if (loaded(level, pos) && from.test(level.getBlockState(pos))
                                && !level.getBlockState(pos).hasBlockEntity() && random.nextDouble() < chance) {
                            level.setBlock(pos, block.defaultBlockState(), UPDATE);
                        }
                    }
                } else if (kind == Kind.RANDOM_BLOCK) {
                    var target = surface.above().offset(offset);
                    if (random.nextDouble() < chance && level.isInWorldBounds(target)) anchors.add(target);
                } else if (from.test(level.getBlockState(surface)) && roadInterval(level, surface, phase) && random.nextDouble() < chance) {
                    var target = kind == Kind.ROAD_PIT ? surface.offset(offset) : surface.above().offset(offset);
                    if (level.isInWorldBounds(target)) anchors.add(target);
                }
            }
        }
        if (kind == Kind.ROAD_TEMPLATE) {
            if (anchors.stream().anyMatch(pos -> !placeable(level, asset, pos))) return false;
            for (var pos : anchors) place(level, asset, pos, random);
        } else {
            if (anchors.stream().anyMatch(pos -> !loaded(level, pos))) return false;
            for (var pos : anchors) {
                if ((kind == Kind.ROAD_BLOCK || kind == Kind.RANDOM_BLOCK) && level.isEmptyBlock(pos)
                        && ground.test(level.getBlockState(pos.below()))) {
                    level.setBlock(pos, block.defaultBlockState(), UPDATE);
                } else if (kind == Kind.ROAD_PIT) {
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

    private boolean roadInterval(ServerLevel level, BlockPos pos, int phase) {
        boolean east = onRoad(level, pos.east()) || onRoad(level, pos.west());
        boolean south = onRoad(level, pos.south()) || onRoad(level, pos.north());
        return (east && Math.floorMod(pos.getX() + phase, interval) == 0)
                || (south && Math.floorMod(pos.getZ() + phase, interval) == 0);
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
