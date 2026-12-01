package dev.regionalmemes.cooking;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.tags.TagKey;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;

/** A snapshot of the loaded, face-connected kitchen starting at the utensil the player opened. */
final class KitchenNetwork {
    private static final TagKey<Block> CONNECTORS = TagKey.create(Registries.BLOCK, Kitchen.id("kitchen_connectors"));
    final List<CookingMenu.Tab> tabs;
    private final Map<BlockPos, BlockPos> previous;

    private KitchenNetwork(List<CookingMenu.Tab> tabs, Map<BlockPos, BlockPos> previous) {
        this.tabs = List.copyOf(tabs);
        this.previous = previous;
    }

    static boolean kitchenBlock(Level level, BlockPos pos) {
        if (!level.hasChunkAt(pos)) return false;
        var state = level.getBlockState(pos);
        return state.is(CONNECTORS) || state.getBlock() instanceof KitchenUtensilBlock;
    }

    static KitchenNetwork discover(Level level, BlockPos origin) {
        var previous = new HashMap<BlockPos, BlockPos>();
        var tabs = new ArrayList<CookingMenu.Tab>();
        var queue = new ArrayDeque<BlockPos>();
        previous.put(origin, origin);
        queue.add(origin);
        while (!queue.isEmpty()) {
            var pos = queue.remove();
            if (level.getBlockEntity(pos) instanceof KitchenUtensilEntity utensil) {
                tabs.add(new CookingMenu.Tab(pos, utensil.getBlockState().getBlock()));
            }
            for (var face : Direction.values()) {
                var next = pos.relative(face);
                if (!previous.containsKey(next) && kitchenBlock(level, next)) {
                    previous.put(next, pos);
                    queue.add(next);
                }
            }
        }
        return new KitchenNetwork(tabs, previous);
    }

    List<BlockPos> pathTo(BlockPos target) {
        var path = new ArrayList<BlockPos>();
        for (var pos = target; previous.containsKey(pos); pos = previous.get(pos)) {
            path.add(pos);
            if (pos.equals(previous.get(pos))) return List.copyOf(path);
        }
        return List.of();
    }
}
