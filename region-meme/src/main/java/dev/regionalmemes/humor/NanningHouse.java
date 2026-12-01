package dev.regionalmemes.humor;

import java.util.ArrayDeque;
import java.util.Comparator;
import java.util.HashSet;
import java.util.Set;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.PoolElementStructurePiece;
import net.minecraft.world.level.levelgen.structure.pools.SinglePoolElement;
import net.minecraft.world.phys.Vec3;

record NanningHouse(BlockPos door, BlockPos entrance, BlockPos exit, BlockPos chest, Set<BlockPos> interior) {
    static NanningHouse find(ServerLevel level, Village village, BlockPos reference, Predicate<BlockPos> available) {
        var chunkPos = village.id().start();
        var chunk = level.getChunkSource().getChunkNow(chunkPos.x(), chunkPos.z());
        if (chunk == null) return null;
        var key = ResourceKey.create(Registries.STRUCTURE, village.id().structure());
        var structure = level.registryAccess().lookupOrThrow(Registries.STRUCTURE).get(key).orElse(null);
        if (structure == null) return null;
        var start = chunk.getStartForStructure(structure.value());
        if (start == null || !start.isValid()) return null;
        return start.getPieces().stream()
                .filter(piece -> piece instanceof PoolElementStructurePiece pool && pool.getElement() instanceof SinglePoolElement element
                        && element.getTemplateLocation() != null && element.getTemplateLocation().getPath().contains("/houses/"))
                .map(piece -> piece.getBoundingBox())
                .filter(box -> box.getCenter().distSqr(reference) <= 24 * 24 && box.getXSpan() <= 20 && box.getZSpan() <= 20
                        && box.getYSpan() <= 20 && box.intersectingChunks().allMatch(pos ->
                                level.getChunkSource().getChunkNow(pos.x(), pos.z()) != null))
                .sorted(Comparator.comparingDouble(box -> box.getCenter().distSqr(reference)))
                .flatMap(box -> BlockPos.betweenClosedStream(box.minX(), box.minY(), box.minZ(), box.maxX(), box.maxY(), box.maxZ())
                        .filter(pos -> available.test(pos) && doorAt(level, pos)).map(pos -> fromDoor(level, box, pos.immutable())))
                .filter(java.util.Objects::nonNull).findFirst().orElse(null);
    }

    private static NanningHouse fromDoor(ServerLevel level, BoundingBox box, BlockPos door) {
        var facing = level.getBlockState(door).getValue(DoorBlock.FACING);
        for (var direction : new Direction[]{facing, facing.getOpposite()}) {
            var inside = door.relative(direction);
            var outside = door.relative(direction.getOpposite());
            if (!standable(level, inside) || !standable(level, outside)) continue;
            var cells = coveredRoom(level, box, door, inside, null);
            if (cells.size() < 5) continue;
            var chest = cells.stream().filter(pos -> pos.distSqr(door) >= 4 && level.isEmptyBlock(pos))
                    .filter(pos -> Direction.Plane.HORIZONTAL.stream().noneMatch(dir ->
                            level.getBlockState(pos.relative(dir)).getBlock() instanceof net.minecraft.world.level.block.ChestBlock))
                    .filter(pos -> coveredRoom(level, box, door, inside, pos).size() == cells.size() - 1)
                    .min(Comparator.comparingLong(BlockPos::asLong)).orElse(null);
            if (chest != null) {
                cells.remove(chest);
                return new NanningHouse(door, inside, outside, chest, Set.copyOf(cells));
            }
        }
        return null;
    }

    private static Set<BlockPos> coveredRoom(ServerLevel level, BoundingBox box, BlockPos door, BlockPos entrance, BlockPos chest) {
        var cells = new HashSet<BlockPos>();
        var queue = new ArrayDeque<BlockPos>();
        cells.add(entrance);
        queue.add(entrance);
        while (!queue.isEmpty()) {
            var pos = queue.remove();
            if (!box.isInside(pos) || level.canSeeSky(pos) || cells.size() > 40) return Set.of();
            for (var direction : Direction.Plane.HORIZONTAL) {
                var next = pos.relative(direction);
                if (next.equals(door) || next.equals(chest)) continue;
                if (doorAt(level, next)) return Set.of();
                if (standable(level, next) && cells.add(next)) queue.add(next);
            }
        }
        return cells;
    }

    static boolean doorAt(ServerLevel level, BlockPos pos) {
        if (!Decoration.loaded(level, pos)) return false;
        var state = level.getBlockState(pos);
        return state.getBlock() instanceof DoorBlock && state.getValue(DoorBlock.HALF) == DoubleBlockHalf.LOWER;
    }

    static boolean standable(ServerLevel level, BlockPos pos) {
        return Decoration.loaded(level, pos) && level.getBlockState(pos.below()).isFaceSturdy(level, pos.below(), Direction.UP)
                && level.getFluidState(pos).isEmpty() && level.getFluidState(pos.above()).isEmpty()
                && level.getBlockState(pos).getCollisionShape(level, pos).isEmpty()
                && level.getBlockState(pos.above()).getCollisionShape(level, pos.above()).isEmpty();
    }

    boolean contains(BlockPos pos) { return interior.contains(pos.atY(entrance.getY()))
            && pos.getY() >= entrance.getY() && pos.getY() <= entrance.getY() + 1; }

    Vec3 entryPoint() { return Vec3.atBottomCenterOf(entrance); }
}
