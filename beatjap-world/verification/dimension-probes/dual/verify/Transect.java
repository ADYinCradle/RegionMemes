package check;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;

// Full columns in a normal world. A noise-only height query would miss the roof and features.
public record Transect(ServerLevel level, int z) {
    static String name(Block block) {
        return BuiltInRegistries.BLOCK.getKey(block).getPath();
    }

    public List<String> read(int fromX, int toX) {
        var rows = new ArrayList<String>();
        rows.add("x\tz\tbiome\tfloorY\tfloor\tairGap\topen\tskyVisible\tskyLight\tblockLight\ttopY\ttop\ty31\ty127\ty255\tlava\twater\tbottomUp");
        for (int x = fromX; x <= toX; x++) rows.add(column(x));
        return rows;
    }

    String column(int x) {
        var chunk = level.getChunk(x >> 4, z >> 4);
        var p = new BlockPos(x, 0, z);
        var runs = new StringJoiner(" ");
        int top = 0, lava = 0, water = 0, gap = 0, floor = -1;
        Block last = null;
        for (int y = 0; y <= level.getMaxY(); y++) {
            var state = chunk.getBlockState(p.atY(y));
            if (state.getBlock() != last) {
                last = state.getBlock();
                runs.add(y + ":" + name(last));
            }
            if (state.is(Blocks.LAVA)) lava++;
            if (state.is(Blocks.WATER)) water++;
            if (!state.isAir()) top = y;
            // Longest air run inside the generation range, even underneath a sealed roof.
            if (y < 128 && y - top > gap) {
                floor = top;
                gap = y - top;
            }
        }
        var row = new StringJoiner("\t");
        row.add(""+x).add(""+z).add(level.getBiome(p.atY(64)).unwrapKey().orElseThrow().identifier().toString());
        if (floor < 0) row.add("-\t-\t0\t-\t-\t-\t-");
        else {
            var air = p.atY(floor + 1);
            row.add(""+floor).add(name(chunk.getBlockState(p.atY(floor)).getBlock())).add(""+gap)
                    .add(""+(floor == top)).add(""+level.canSeeSky(air))
                    .add(""+level.getBrightness(LightLayer.SKY, air)).add(""+level.getBrightness(LightLayer.BLOCK, air));
        }
        row.add(""+top);
        for (int y : new int[]{top, 31, 127, 255}) row.add(name(chunk.getBlockState(p.atY(y)).getBlock()));
        return row.add(""+lava).add(""+water).add(runs.toString()).toString();
    }
}
