package dev.beatjapworld;

import com.mojang.serialization.MapCodec;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureProcessor;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo;

import java.util.ArrayDeque;
import java.util.HashSet;
import java.util.List;

final class CountyBankProcessor implements StructureProcessor {
    static final MapCodec<CountyBankProcessor> CODEC = MapCodec.unit(new CountyBankProcessor());
    private static final int LAST = 95;
    private static final int MAX_SOIL = 3;
    private static final int CLEARANCE = 3;
    private static final int MAX_DROP = 24;
    private static final int MAX_DEPTH = 32;
    private static final int SHORE_RADIUS = 6;
    private static final BlockState SOURCE = Blocks.WATER.defaultBlockState();
    private static final BlockState PILE = Blocks.STONE_BRICK_WALL.defaultBlockState()
            .setValue(BlockStateProperties.WATERLOGGED, true);

    @Override
    public MapCodec<CountyBankProcessor> codec() {
        return CODEC;
    }

    @Override
    public List<StructureBlockInfo> finalizeProcessing(ServerLevelAccessor level, BlockPos origin, BlockPos reference,
            List<StructureBlockInfo> original, List<StructureBlockInfo> placed, StructurePlaceSettings settings) {
        if (!(level instanceof WorldGenRegion region)) return placed;
        int drop = origin.getY() - region.getSeaLevel();
        if (drop <= CLEARANCE || drop > MAX_DROP) return placed;

        var opposite = StructureTemplate.calculateRelativePosition(settings, new BlockPos(LAST, 0, LAST));
        var footprint = BoundingBox.fromCorners(origin, origin.offset(opposite));
        // The template supplies paired local and rotated positions clipped to this chunk.
        for (int i = 0; i < original.size(); i++) {
            var local = original.get(i).pos();
            if (local.getY() != 0) continue;
            int x = local.getX(), z = local.getZ();
            if (x != 0 && x != LAST && z != 0 && z != LAST) continue;
            // Five-block bays put piers at both corners and beside the four-wide gates.
            support(region, footprint, placed.get(i).pos(), (x + z) % 5, placed);
        }
        return placed;
    }

    private static void support(WorldGenRegion region, BoundingBox footprint, BlockPos floor, int bay,
            List<StructureBlockInfo> placed) {
        int sea = region.getSeaLevel();
        var surface = floor.atY(sea - 1);
        if (region.getBlockState(surface) != SOURCE) return;

        var top = floor.below();
        while (floor.getY() - top.getY() <= MAX_SOIL && region.getBlockState(top).is(Blocks.DIRT)) top = top.below();
        if (top.getY() < sea + CLEARANCE) return;
        for (int y = top.getY(); y >= sea; y--) {
            if (!region.getBlockState(floor.atY(y)).isAir()) return;
        }
        if (!openWater(region, footprint, surface)) return;

        int bottom;
        if (bay == 0) {
            var bed = surface.below();
            while (region.getBlockState(bed) == SOURCE) {
                if (sea - bed.getY() > MAX_DEPTH) return;
                bed = bed.below();
            }
            if (!region.getBlockState(bed).isFaceSturdy(region, bed, Direction.UP)) return;
            for (int y = bed.getY() + 1; y < sea; y++) placed.add(new StructureBlockInfo(floor.atY(y), PILE, null));
            bottom = sea;
        } else {
            int depth = bay == 1 || bay == 4 ? 5 : 4;
            bottom = Math.max(sea + CLEARANCE, floor.getY() - depth);
        }
        for (int y = bottom; y <= top.getY(); y++) {
            var block = bay == 0 && y == floor.getY() - 5 ? Blocks.CHISELED_STONE_BRICKS : Blocks.STONE_BRICKS;
            placed.add(new StructureBlockInfo(floor.atY(y), block.defaultBlockState(), null));
        }
    }

    private static boolean openWater(WorldGenRegion region, BoundingBox footprint, BlockPos surface) {
        var queue = new ArrayDeque<BlockPos>();
        var seen = new HashSet<BlockPos>();
        queue.add(surface);
        seen.add(surface);
        while (!queue.isEmpty()) {
            var current = queue.remove();
            for (var direction : Direction.Plane.HORIZONTAL) {
                var p = current.relative(direction);
                if (p.distManhattan(surface) > SHORE_RADIUS || !seen.add(p)) continue;
                var state = region.getBlockState(p);
                // A neighboring chunk may already have placed its waterlogged pier.
                if (state != PILE && (state != SOURCE || !region.getBlockState(p.above()).isAir())) continue;
                if (!footprint.isInside(p.getX(), footprint.minY(), p.getZ())
                        && region.getHeight(Heightmap.Types.WORLD_SURFACE, p.getX(), p.getZ()) == region.getSeaLevel()) return true;
                queue.add(p);
            }
        }
        return false;
    }
}
