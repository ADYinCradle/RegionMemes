package dev.beatjap.fortification;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.serialization.JsonOps;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;

record SitePlan(BlockPos size, BlockPos entry, BlockPos crate, List<BlockPos> reserved, List<BlockPos> supports,
                List<Cell> blocks, Map<Item, Integer> materials) {
    private static final Map<String, Map<Direction, SitePlan>> PLANS = load();

    record Cell(BlockPos offset, BlockState state) {
        Cell rotate(Rotation rotation) {
            var facing = BlockStateProperties.HORIZONTAL_FACING;
            return new Cell(offset.rotate(rotation), state.hasProperty(facing)
                    ? state.setValue(facing, rotation.rotate(state.getValue(facing))) : state);
        }
    }

    static SitePlan get(String site, Direction facing) {
        return PLANS.get(site).get(facing);
    }

    private static Map<String, Map<Direction, SitePlan>> load() {
        var plans = new HashMap<String, Map<Direction, SitePlan>>();
        try (var reader = new InputStreamReader(SitePlan.class.getResourceAsStream("emplaced_sites.json"), StandardCharsets.UTF_8)) {
            JsonParser.parseReader(reader).getAsJsonObject().getAsJsonObject("sites").entrySet().forEach(entry -> {
                var data = entry.getValue().getAsJsonObject();
                var facing = Direction.byName(data.get("facing").getAsString());
                var plan = read(data);
                var variants = new EnumMap<Direction, SitePlan>(Direction.class);
                for (Rotation rotation : Rotation.values()) {
                    variants.put(rotation.rotate(facing), plan.rotate(rotation));
                }
                plans.put(entry.getKey(), Map.copyOf(variants));
            });
        } catch (IOException problem) {
            throw new UncheckedIOException(problem);
        }
        return Map.copyOf(plans);
    }

    private static SitePlan read(JsonObject data) {
        var supports = new ArrayList<BlockPos>();
        var blocks = new ArrayList<Cell>();
        var materials = new LinkedHashMap<Item, Integer>();
        for (var element : data.getAsJsonArray("blocks")) {
            var block = element.getAsJsonObject();
            var offset = pos(block.get("pos"));
            // The floor is a footprint on existing terrain, never a source of free blocks.
            if (offset.getY() < 0) {
                supports.add(offset);
                continue;
            }
            block.add("properties", block.get("state"));
            var state = BlockState.FULL_CODEC.parse(JsonOps.INSTANCE, block).getOrThrow();
            blocks.add(new Cell(offset, state));
            materials.merge(state.getBlock().asItem(), 1, Integer::sum);
        }
        var reserved = BlockPos.CODEC.listOf().parse(JsonOps.INSTANCE, data.get("reserved")).getOrThrow();
        return new SitePlan(pos(data.get("size")), pos(data.get("entry")), pos(data.get("crate")), reserved,
                supports, blocks, Collections.unmodifiableMap(materials));
    }

    private static BlockPos pos(JsonElement value) {
        return BlockPos.CODEC.parse(JsonOps.INSTANCE, value).getOrThrow();
    }

    private SitePlan rotate(Rotation rotation) {
        return new SitePlan(size, entry.rotate(rotation), crate.rotate(rotation),
                reserved.stream().map(pos -> pos.rotate(rotation)).toList(),
                supports.stream().map(pos -> pos.rotate(rotation)).toList(),
                blocks.stream().map(cell -> cell.rotate(rotation)).toList(), materials);
    }
}
