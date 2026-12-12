package dev.regionalmemes.humor;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashSet;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.NbtOps;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiTypes;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.CropBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.entity.TrappedChestBlockEntity;

final class FeudHarvest {
    private static final int PARCEL_SLOTS = 54;
    private static final int FARM_RANGE = 96;
    private record Crop(BlockPos pos, CropBlock block) {}

    static void collect(Meme.Context context, String line) {
        var level = context.level();
        var village = context.village();
        var capital = Villages.get(level).nearest(village, FeudSites.BEIJING, FeudSites.CAPITAL_RADIUS).orElse(null);
        if (capital == null) return;
        var crops = matureCrops(level, village);
        int quota = crops.size() / 2;
        if (quota == 0) return;
        var parcels = parcels(level, capital, context);
        var random = Villages.random(level, village.id(), MemeEvents.day(level));
        boolean collected = false;
        for (int i = 0; i < quota; i++) {
            int next = i + random.nextInt(crops.size() - i);
            java.util.Collections.swap(crops, i, next);
            var crop = crops.get(i);
            var state = level.getBlockState(crop.pos);
            var proposed = new SimpleContainer(PARCEL_SLOTS);
            for (int slot = 0; slot < PARCEL_SLOTS; slot++) proposed.setItem(slot, parcels.getItem(slot).copy());
            var drops = Block.getDrops(state, level, crop.pos, null);
            if (!drops.stream().allMatch(stack -> insert(proposed, stack.copy()).isEmpty())) break;
            if (!drops.isEmpty() && level.setBlock(crop.pos, crop.block.getStateForAge(0), Block.UPDATE_ALL)) {
                parcels = proposed;
                collected = true;
            }
        }
        if (!collected) return;
        save(level, capital, context, parcels);
        var farmer = context.speaker();
        if (farmer != null && Humor.regionOf(farmer).filter(FeudSites.HEBEI::equals).isPresent()) {
            HumorSpeech.say(level, farmer, line, 100);
        }
    }

    private static List<Crop> matureCrops(ServerLevel level, Village village) {
        var plots = level.getPoiManager().getInRange(poi -> poi.is(PoiTypes.FARMER), village.center(), FARM_RANGE,
                        PoiManager.Occupancy.IS_OCCUPIED)
                .map(record -> record.getPos())
                .filter(pos -> village.contains(pos, 0) && Decoration.loaded(level, pos)
                        && level.getBlockState(pos).is(Blocks.COMPOSTER))
                .sorted(Comparator.comparingDouble((BlockPos pos) -> village.center().distSqr(pos)).thenComparing(pos -> pos))
                .limit(32).toList();
        var found = new LinkedHashSet<BlockPos>();
        for (var plot : plots) {
            BlockPos.betweenClosedStream(plot.offset(-6, -2, -6), plot.offset(6, 2, 6))
                    .filter(pos -> village.contains(pos, 0) && Decoration.loaded(level, pos))
                    .filter(pos -> level.getBlockState(pos.below()).is(Blocks.FARMLAND))
                    .forEach(pos -> found.add(pos.immutable()));
        }
        var crops = new ArrayList<Crop>();
        for (var pos : found) {
            var state = level.getBlockState(pos);
            if (state.getBlock() instanceof CropBlock crop && crop.isMaxAge(state)) crops.add(new Crop(pos, crop));
        }
        return crops;
    }

    static void deliver(Meme.Context context) {
        var level = context.level();
        if (level.getGameTime() % 100 != 0) return;
        var village = context.village();
        var parcels = parcels(level, village, context);
        if (parcels.isEmpty()) return;
        var key = context.rule().withPrefix("harvest/");
        var data = village.state(key);
        var chest = data.getLong("chest").map(BlockPos::of)
                .filter(pos -> Decoration.loaded(level, pos)).map(level::getBlockEntity)
                .filter(FeudHarvest::isDeliveryChest).map(ChestBlockEntity.class::cast).orElse(null);
        if (chest == null) chest = findChest(level, village);
        if (chest == null) chest = placeChest(level, village);
        if (chest == null) return;
        for (int i = 0; i < parcels.getContainerSize(); i++) parcels.setItem(i, insert(chest, parcels.getItem(i)));
        chest.setChanged();
        data.putLong("chest", chest.getBlockPos().asLong());
        village.setState(key, data);
        save(level, village, context, parcels);
    }

    private static boolean isDeliveryChest(BlockEntity entity) {
        return entity instanceof ChestBlockEntity && !(entity instanceof TrappedChestBlockEntity);
    }

    private static ChestBlockEntity findChest(ServerLevel level, Village village) {
        return village.bounds().intersectingChunks().map(chunk -> level.getChunkSource().getChunkNow(chunk.x(), chunk.z()))
                .filter(java.util.Objects::nonNull).flatMap(chunk -> chunk.getBlockEntities().values().stream())
                .filter(entity -> isDeliveryChest(entity) && village.contains(entity.getBlockPos(), 0))
                .map(ChestBlockEntity.class::cast)
                .min(Comparator.comparingDouble(entity -> entity.getBlockPos().distSqr(village.center()))).orElse(null);
    }

    private static ChestBlockEntity placeChest(ServerLevel level, Village village) {
        var center = village.center();
        var target = BlockPos.betweenClosedStream(center.offset(-8, 0, -8), center.offset(8, 0, 8))
                .filter(pos -> village.contains(pos, 0)).map(pos -> FeudSites.surface(level, pos.getX(), pos.getZ()))
                .filter(pos -> pos != null && level.isStateAtPosition(pos,
                        state -> state.is(BlockTags.DIRT) || state.is(Blocks.GRASS_BLOCK)))
                .map(BlockPos::above).filter(pos -> FeudSites.standing(level, pos))
                .min(Comparator.comparingDouble(pos -> pos.atY(center.getY()).distSqr(center))).orElse(null);
        if (target == null || !level.setBlock(target, Blocks.CHEST.defaultBlockState(), Block.UPDATE_ALL)) return null;
        return level.getBlockEntity(target) instanceof ChestBlockEntity chest ? chest : null;
    }

    private static SimpleContainer parcels(ServerLevel level, Village village, Meme.Context context) {
        var data = village.state(context.rule().withPrefix("harvest/"));
        var parcels = new SimpleContainer(PARCEL_SLOTS);
        var tag = data.get("parcels");
        if (tag != null) {
            var ops = level.registryAccess().createSerializationContext(NbtOps.INSTANCE);
            var stacks = ItemStack.CODEC.listOf().parse(ops, tag).result().orElse(List.of());
            for (int i = 0; i < Math.min(PARCEL_SLOTS, stacks.size()); i++) parcels.setItem(i, stacks.get(i));
        }
        return parcels;
    }

    private static void save(ServerLevel level, Village village, Meme.Context context, SimpleContainer parcels) {
        var key = context.rule().withPrefix("harvest/");
        var data = village.state(key);
        var stacks = parcels.getItems().stream().filter(stack -> !stack.isEmpty()).toList();
        if (stacks.isEmpty()) data.remove("parcels");
        else {
            var ops = level.registryAccess().createSerializationContext(NbtOps.INSTANCE);
            data.put("parcels", ItemStack.CODEC.listOf().encodeStart(ops, stacks).getOrThrow());
        }
        village.setState(key, data);
    }

    private static ItemStack insert(Container destination, ItemStack stack) {
        if (stack.isEmpty()) return ItemStack.EMPTY;
        var remaining = stack.copy();
        for (int i = 0; i < destination.getContainerSize() && !remaining.isEmpty(); i++) {
            var existing = destination.getItem(i);
            if ((!existing.isEmpty() && !ItemStack.isSameItemSameComponents(remaining, existing))
                    || !destination.canPlaceItem(i, remaining)) continue;
            int count = Math.min(remaining.getCount(), remaining.getMaxStackSize() - existing.getCount());
            if (count <= 0) continue;
            destination.setItem(i, remaining.copyWithCount(existing.getCount() + count));
            remaining.shrink(count);
        }
        return remaining;
    }

    private FeudHarvest() {}
}
