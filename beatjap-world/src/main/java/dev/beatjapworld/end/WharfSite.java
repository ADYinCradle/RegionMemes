package dev.beatjapworld.end;

import java.util.function.Predicate;
import java.util.function.ToIntFunction;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.levelgen.structure.BoundingBox;

record WharfSite(BlockPos origin, Rotation turn) {
    // Inclusive x limits for each of the 14 supported rows of end/island_wharf.
    private static final int[] LEFT =  {11, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 7, 10};
    private static final int[] RIGHT = {13,19,19,19,19,19,19,19,19,19,18,17,16,14};

    BlockPos at(int x, int z) {
        return origin.offset(new BlockPos(x, 0, z).rotate(turn));
    }

    BoundingBox bounds() {
        return BoundingBox.fromCorners(origin, at(20, 18).above(11));
    }

    // Lower is better. Use the same profile for base noise and the actual terrain.
    int score(ToIntFunction<BlockPos> height, Predicate<BlockPos> stone) {
        int y = origin.getY();
        int tip = height.applyAsInt(at(12, 18));
        if (tip > y - 3 || height.applyAsInt(at(12, 22)) > y - 8) return -1;
        for (int x = 11; x <= 13; x++) {
            int previous = y;
            for (int z = -1; z >= -4; z--) {
                var p = at(x, z);
                int h = height.applyAsInt(p);
                if (z == -1 && h != y || Math.abs(h - y) > 1 || Math.abs(h - previous) > 1
                        || !stone.test(p.atY(h))) return -1;
                previous = h;
            }
        }
        int cut = 0;
        for (int z = 0; z <= 13; z++) {
            for (int x = LEFT[z]; x <= RIGHT[z]; x++) {
                var p = at(x, z);
                int h = height.applyAsInt(p);
                if (h > y + 1 || !stone.test(p.below()) || h >= y && !stone.test(p)) return -1;
                if (h == y + 1) {
                    if (!stone.test(p.above())) return -1;
                    cut++;
                }
            }
        }
        for (int z = 14; z <= 18; z++) {
            for (int x = 10; x <= 14; x++) {
                var p = at(x, z);
                int h = height.applyAsInt(p);
                if (h > y || h == y && !stone.test(p)) return -1;
            }
        }
        // Keep two air blocks beneath both projecting eaves.
        for (int z = 1; z <= 11; z++) {
            if (height.applyAsInt(at(0, z)) > y + 3 || z <= 9 && height.applyAsInt(at(20, z)) > y + 1) return -1;
        }
        return cut + Math.max(0, tip);
    }
}
