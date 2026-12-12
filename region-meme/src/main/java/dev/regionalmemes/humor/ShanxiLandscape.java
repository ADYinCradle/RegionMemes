package dev.regionalmemes.humor;

import java.util.Arrays;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.phys.AABB;

final class ShanxiLandscape {
    private static final int UPDATE = Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE;
    private static final Identifier MANSION = Identifier.parse("beatjap_world:humor/coal_boss_mansion");

    static void decorate(Meme.Context context) {
        var level = context.level();
        var village = context.village();
        var key = context.rule().withPrefix("landscape/");
        var state = village.state(key);
        if (state.getBooleanOr("mansion", false) && state.getIntOr("tunnels", 0) == 3) return;
        var bounds = village.bounds();
        var pieces = pieces(level, village);
        var random = Villages.random(level, village.id(), level.getGameTime() / 100);
        boolean changed = false;
        if (!state.getBooleanOr("mansion", false) && mansion(level, bounds, pieces, random)) {
            state.putBoolean("mansion", true);
            changed = true;
        }
        int tunnels = state.getIntOr("tunnels", 0);
        if (tunnels < 3) {
            var entrances = state.getLongArray("entrances").orElse(new long[0]);
            var entrance = tunnel(level, bounds, random, entrances);
            if (entrance != null) {
                entrances = Arrays.copyOf(entrances, entrances.length + 1);
                entrances[entrances.length - 1] = entrance.asLong();
                state.putLongArray("entrances", entrances);
                state.putInt("tunnels", tunnels + 1);
                changed = true;
            }
        }
        if (changed) village.setState(key, state);
    }

    static void collapse(Meme.Context context) {
        var level = context.level();
        var village = context.village();
        var bounds = village.bounds();
        var pieces = pieces(level, village);
        var random = Villages.random(level, village.id(), MemeEvents.day(level) ^ 0x40CB6086L);
        int remaining = 1 + random.nextInt(2);
        for (int attempt = 0; attempt < 128 && remaining > 0; attempt++) {
            var column = sample(bounds, random);
            if (!Decoration.loaded(level, column.atY(village.center().getY()))) continue;
            var center = surface(level, column);
            var pit = volume(center.offset(-1, -2, -1), 3, 3, 3);
            if (!fits(level, bounds, pit) || touchesPiece(pieces, pit.inflatedBy(1, 0, 1))) continue;
            var danger = AABB.of(pit.inflatedBy(2, 4, 2));
            if (level.players().stream().anyMatch(player -> danger.intersects(player.getBoundingBox()))) continue;
            if (!BlockPos.betweenClosedStream(pit).allMatch(pos -> pos.getY() == pit.maxY()
                        ? surfaceGround(level, pos, true) : natural(level, pos))
                    || !BlockPos.betweenClosedStream(pit.moved(0, 3, 0))
                            .allMatch(pos -> level.isEmptyBlock(pos) && !WorldHumor.protectedBlock(level, pos))) continue;
            BlockPos.betweenClosedStream(pit).forEach(pos -> level.setBlock(pos, Blocks.AIR.defaultBlockState(), UPDATE));
            remaining--;
        }
    }

    private static BlockPos tunnel(ServerLevel level, BoundingBox bounds, RandomSource random, long[] entrances) {
        for (int attempt = 0; attempt < 40; attempt++) {
            var column = sample(bounds, random);
            if (!Decoration.loaded(level, column.atY(bounds.minY()))) continue;
            var floor = surface(level, column).below(12 + random.nextInt(18));
            if (Arrays.stream(entrances).anyMatch(packed -> floor.distSqr(BlockPos.of(packed)) < 49)) continue;
            int length = 11 + random.nextInt(7);
            boolean east = random.nextBoolean();
            var mine = volume(floor, east ? length : 2, 3, east ? 2 : length);
            if (!fits(level, bounds, mine)) continue;
            var tunnelSpace = AABB.of(mine);
            if (level.players().stream().anyMatch(player -> tunnelSpace.intersects(player.getBoundingBox()))) continue;
            var ceiling = new BoundingBox(mine.minX(), mine.maxY() + 1, mine.minZ(), mine.maxX(), mine.maxY() + 1, mine.maxZ());
            if (!BlockPos.betweenClosedStream(ceiling).allMatch(pos -> natural(level, pos))
                    || !BlockPos.betweenClosedStream(mine).allMatch(pos -> natural(level, pos)
                            || level.isEmptyBlock(pos) && !WorldHumor.protectedBlock(level, pos))) continue;
            BlockPos.betweenClosedStream(mine).forEach(pos -> level.setBlock(pos, Blocks.AIR.defaultBlockState(), UPDATE));
            for (int offset = 2; offset < length; offset += 5) {
                var beam = east ? floor.east(offset) : floor.south(offset);
                level.setBlock(beam, Blocks.OAK_FENCE.defaultBlockState(), Block.UPDATE_ALL);
                level.setBlock(beam.above(), Blocks.OAK_FENCE.defaultBlockState(), Block.UPDATE_ALL);
                level.setBlock(beam.above(2), Blocks.OAK_PLANKS.defaultBlockState(), UPDATE);
                level.setBlock((east ? beam.south() : beam.east()).above(2), Blocks.OAK_PLANKS.defaultBlockState(), UPDATE);
            }
            return floor;
        }
        return null;
    }

    private static boolean mansion(ServerLevel level, BoundingBox bounds, List<BoundingBox> pieces, RandomSource random) {
        var template = level.getStructureTemplateManager().get(MANSION).orElse(null);
        return template != null && mansion(level, bounds, pieces, random, template)
                || mansion(level, bounds, pieces, random, null);
    }

    private static boolean mansion(ServerLevel level, BoundingBox bounds, List<BoundingBox> pieces, RandomSource random,
            StructureTemplate template) {
        int width = template == null ? 7 : template.getSize().getX();
        int height = template == null ? 5 : template.getSize().getY();
        int length = template == null ? 7 : template.getSize().getZ();
        for (int attempt = 0; attempt < 48; attempt++) {
            var column = sample(bounds, random).offset(-width / 2, 0, -length / 2);
            var footprint = volume(column.atY(bounds.minY()), width, 1, length);
            if (!fits(level, bounds, footprint) || touchesPiece(pieces, footprint.inflatedBy(1, 0, 1))) continue;
            var floors = BlockPos.betweenClosedStream(footprint).map(pos -> surface(level, pos)).toList();
            if (!floors.stream().allMatch(pos -> surfaceGround(level, pos, false))) continue;
            int top = floors.stream().mapToInt(BlockPos::getY).max().orElseThrow();
            if (floors.stream().anyMatch(pos -> top - pos.getY() > 2)) continue;
            var origin = column.atY(top + 1);
            var space = volume(origin, width, height, length);
            if (!fits(level, bounds, space) || !BlockPos.betweenClosedStream(space).allMatch(pos -> openSpace(level, pos))) continue;
            var mansionSpace = AABB.of(space);
            if (level.players().stream().anyMatch(player -> mansionSpace.intersects(player.getBoundingBox()))) continue;
            if (template != null && !placeTemplate(level, template, origin, random)) continue;
            for (var floor : floors) {
                for (int y = floor.getY() + 1; y <= top; y++) {
                    level.setBlock(floor.atY(y), Blocks.STONE_BRICKS.defaultBlockState(), UPDATE);
                }
            }
            if (template == null) placeholder(level, origin);
            return true;
        }
        return false;
    }

    private static boolean placeTemplate(ServerLevel level, StructureTemplate template, BlockPos origin, RandomSource random) {
        var settings = new StructurePlaceSettings().setIgnoreEntities(true).setKnownShape(true);
        return template.placeInWorld(level, origin, origin, settings, random, UPDATE);
    }

    private static void placeholder(ServerLevel level, BlockPos origin) {
        BlockPos.betweenClosedStream(origin, origin.offset(6, 4, 6)).forEach(pos -> {
            int x = pos.getX() - origin.getX();
            int y = pos.getY() - origin.getY();
            int z = pos.getZ() - origin.getZ();
            boolean wall = x == 0 || x == 6 || z == 0 || z == 6;
            if (y == 0 || y == 4) level.setBlock(pos, Blocks.STONE_BRICKS.defaultBlockState(), UPDATE);
            else if (z == 0 && y == 3 && (x == 2 || x == 4)) level.setBlock(pos, Blocks.GOLD_BLOCK.defaultBlockState(), UPDATE);
            else if (wall && (z != 0 || x != 3 || y == 3)) level.setBlock(pos,
                    (y == 2 && (x == 1 || x == 5) ? Blocks.GLASS : Blocks.SMOOTH_SANDSTONE).defaultBlockState(), UPDATE);
            else if (!level.isEmptyBlock(pos)) level.setBlock(pos, Blocks.AIR.defaultBlockState(), UPDATE);
        });
    }

    private static List<BoundingBox> pieces(ServerLevel level, Village village) {
        var id = village.id();
        var chunk = level.getChunkSource().getChunkNow(id.start().x(), id.start().z());
        if (chunk == null) return List.of(village.bounds());
        var bounds = village.bounds();
        return level.registryAccess().lookupOrThrow(Registries.STRUCTURE).get(id.structure()).map(holder -> {
            var start = chunk.getStartForStructure(holder.value());
            return start == null ? List.<BoundingBox>of() : start.getPieces().stream().map(StructurePiece::getBoundingBox)
                    .filter(piece -> (long) piece.getXSpan() * piece.getZSpan()
                            < (long) bounds.getXSpan() * bounds.getZSpan() / 2).toList();
        }).orElseGet(List::of);
    }

    private static boolean touchesPiece(List<BoundingBox> pieces, BoundingBox area) {
        return pieces.stream().anyMatch(piece -> piece.intersects(area.minX(), area.minZ(), area.maxX(), area.maxZ()));
    }

    private static boolean natural(ServerLevel level, BlockPos pos) {
        return WorldHumor.terrain(level.getBlockState(pos)) && !WorldHumor.protectedBlock(level, pos);
    }

    private static boolean surfaceGround(ServerLevel level, BlockPos pos, boolean allowPath) {
        var state = level.getBlockState(pos);
        return (allowPath || !state.is(Blocks.DIRT_PATH))
                && (state.is(Blocks.GRASS_BLOCK) || WorldHumor.pavement(state) || WorldHumor.terrain(state))
                && !WorldHumor.protectedBlock(level, pos);
    }

    private static boolean openSpace(ServerLevel level, BlockPos pos) {
        var state = level.getBlockState(pos);
        return (state.isAir() || state.is(Blocks.SHORT_GRASS) || state.is(Blocks.TALL_GRASS)
                || state.is(Blocks.FERN) || state.is(Blocks.LARGE_FERN) || state.is(Blocks.DEAD_BUSH))
                && !WorldHumor.protectedBlock(level, pos);
    }

    private static boolean fits(ServerLevel level, BoundingBox bounds, BoundingBox area) {
        return area.minX() >= bounds.minX() && area.maxX() <= bounds.maxX() && area.minZ() >= bounds.minZ()
                && area.maxZ() <= bounds.maxZ() && area.minY() >= level.getMinY() && area.maxY() < level.getMaxY()
                && area.intersectingChunks().allMatch(chunk -> level.getChunkSource().getChunkNow(chunk.x(), chunk.z()) != null);
    }

    private static BlockPos sample(BoundingBox bounds, RandomSource random) {
        return new BlockPos(bounds.minX() + random.nextInt(bounds.getXSpan()), 0,
                bounds.minZ() + random.nextInt(bounds.getZSpan()));
    }

    private static BlockPos surface(ServerLevel level, BlockPos pos) {
        return pos.atY(level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, pos.getX(), pos.getZ()) - 1);
    }

    private static BoundingBox volume(BlockPos pos, int width, int height, int length) {
        return BoundingBox.fromCorners(pos, pos.offset(width - 1, height - 1, length - 1));
    }

    private ShanxiLandscape() {}
}
