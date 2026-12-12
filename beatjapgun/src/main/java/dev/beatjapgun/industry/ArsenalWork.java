package dev.beatjapgun.industry;

import dev.beatjapgun.power.processor.ProcessorBlockEntity;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Predicate;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Container;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.state.properties.ChestType;
import net.neoforged.neoforge.transfer.ResourceHandler;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.item.VanillaContainerWrapper;
import net.neoforged.neoforge.transfer.transaction.Transaction;
import net.neoforged.neoforge.transfer.transaction.TransactionContext;

final class ArsenalWork {
    private static final Predicate<ItemStack> FUEL = stack -> stack.has(DataComponents.COOKING_FUEL);
    private final List<ResourceHandler<ItemResource>> chests;
    private final ResourceHandler<ItemResource> machine;

    private ArsenalWork(List<ResourceHandler<ItemResource>> chests, Container machine) {
        this.chests = chests;
        this.machine = VanillaContainerWrapper.of(machine);
    }

    static void run(ServerLevel level, BlockPos pos) {
        var entity = level.getBlockEntity(pos);
        if (entity instanceof PoweredContainerBlockEntity machine && machine.isDamaged()) return;
        var chests = adjacentChests(level, pos);
        if (chests.isEmpty()) return;

        switch (entity) {
            case SteelFurnaceBlockEntity furnace -> new ArsenalWork(chests, furnace).smelt(level, furnace);
            case LatheBlockEntity lathe -> new ArsenalWork(chests, lathe).cut(level, lathe);
            case AmmoPressBlockEntity press -> new ArsenalWork(chests, press).press(press);
            case ProcessorBlockEntity processor -> new ArsenalWork(chests, processor).process(processor);
            case null, default -> {}
        }
    }

    private static List<ResourceHandler<ItemResource>> adjacentChests(ServerLevel level, BlockPos site) {
        var chests = new ArrayList<ResourceHandler<ItemResource>>();
        var visited = new HashSet<BlockPos>();
        for (var side : Direction.values()) {
            var pos = site.relative(side);
            if (!level.isLoaded(pos) || visited.contains(pos) || !(level.getBlockEntity(pos) instanceof ChestBlockEntity chest)) continue;
            var state = chest.getBlockState();
            if (state.getValue(ChestBlock.TYPE) != ChestType.SINGLE) {
                var other = ChestBlock.getConnectedBlockPos(pos, state);
                if (!level.isLoaded(other)) continue;
                if (visited.add(other) && level.getBlockEntity(other) instanceof ChestBlockEntity half)
                    chests.add(VanillaContainerWrapper.of(half));
            }
            visited.add(pos);
            chests.add(VanillaContainerWrapper.of(chest));
        }
        return chests;
    }

    private void smelt(ServerLevel level, SteelFurnaceBlockEntity furnace) {
        if (!drain(SteelFurnaceBlockEntity.OUTPUT) || !drainSpentFuel(SteelFurnaceBlockEntity.FUEL)) return;
        // The furnace decrements burn time before checking the next batch.
        int heat = furnace.remainingFuelTicks() - 1;
        for (var holder : level.recipeAccess().getRecipes()) {
            if (!(holder.value() instanceof SteelSmeltingRecipe recipe) || !hasRoom(recipe.result().create())) continue;
            if (loadSmelting(recipe.first(), recipe.second(), heat) || loadSmelting(recipe.second(), recipe.first(), heat)) return;
        }
    }

    private boolean loadSmelting(SteelSmeltingRecipe.CountedIngredient left, SteelSmeltingRecipe.CountedIngredient right, int heat) {
        try (var batch = Transaction.openRoot()) {
            if (!stock(SteelFurnaceBlockEntity.INPUT_LEFT, left.count(), left::accepts, batch)
                    || !stock(SteelFurnaceBlockEntity.INPUT_RIGHT, right.count(), right::accepts, batch)
                    || !refuel(SteelFurnaceBlockEntity.FUEL, heat, batch)) return false;
            batch.commit();
            return true;
        }
    }

    private void cut(ServerLevel level, LatheBlockEntity lathe) {
        if (!drain(LatheBlockEntity.OUTPUT) || lathe.isPowered() || !drainSpentFuel(LatheBlockEntity.FUEL)) return;
        var recipe = LatheBlockEntity.findRecipe(level.recipeAccess(), lathe.selectedRecipeId());
        if (recipe == null || !hasRoom(recipe.result().create())) return;
        try (var batch = Transaction.openRoot()) {
            var copyBase = recipe.copyBase().orElse(null);
            if (!stock(LatheBlockEntity.INPUT, recipe.input().count(), recipe.input().ingredient()::test, batch)
                    || recipe.blueprint().isPresent() && !stock(LatheBlockEntity.BLUEPRINT, 1, recipe::acceptsBlueprint, batch)
                    || copyBase != null && (!stock(LatheBlockEntity.TEMPLATE, 1, LatheRecipe::isOrdnanceTemplate, batch)
                        || !stock(LatheBlockEntity.COPY_BASE, copyBase.count(), copyBase.ingredient()::test, batch))
                    || !lathe.hasMotorPower() && !refuel(LatheBlockEntity.FUEL, lathe.remainingFuelTicks(), batch)) return;
            batch.commit();
        }
    }

    private void press(AmmoPressBlockEntity press) {
        if (!drain(AmmoPressBlockEntity.OUTPUT) || !press.hasMotorPower() || !hasRoom(press.caliber().batch())) return;
        try (var batch = Transaction.openRoot()) {
            if (!stock(AmmoPressBlockEntity.CASES, AmmoPressBlockEntity.CASE_COST, stack -> AmmoPressBlockEntity.accepts(AmmoPressBlockEntity.CASES, stack), batch)
                    || !stock(AmmoPressBlockEntity.POWDER, AmmoPressBlockEntity.POWDER_COST, stack -> AmmoPressBlockEntity.accepts(AmmoPressBlockEntity.POWDER, stack), batch)
                    || !(stock(AmmoPressBlockEntity.METAL, 1, stack -> AmmoPressBlockEntity.metalCost(stack) == 1, batch)
                        || stock(AmmoPressBlockEntity.METAL, 2, stack -> AmmoPressBlockEntity.metalCost(stack) == 2, batch))) return;
            batch.commit();
        }
    }

    private void process(ProcessorBlockEntity processor) {
        if (!drain(processor.kind.output)) return;
        for (var plan : processor.loadingPlans()) {
            if (!hasRoom(plan.result())) continue;
            try (var batch = Transaction.openRoot()) {
                if (!plan.missing().stream().allMatch(need -> supply(need, batch))) continue;
                batch.commit();
                return;
            }
        }
    }

    private boolean drainSpentFuel(int slot) {
        var resource = machine.getResource(slot);
        return resource.isEmpty() || FUEL.test(resource.toStack()) || drain(slot);
    }

    private boolean refuel(int slot, int heat, TransactionContext batch) {
        return heat > ArsenalWorker.WORK_INTERVAL || stock(slot, 1, FUEL, batch) || heat > 0;
    }

    private boolean hasRoom(ItemStack result) {
        var item = ItemResource.of(result);
        int remaining = result.getCount();
        for (var chest : chests) {
            for (int slot = 0; slot < chest.size(); slot++) {
                var stored = chest.getResource(slot);
                if (stored.isEmpty() || stored.equals(item)) {
                    remaining -= chest.getCapacityAsInt(slot, item) - chest.getAmountAsInt(slot);
                    if (remaining <= 0) return true;
                }
            }
        }
        return false;
    }

    private boolean drain(int slot) {
        var item = machine.getResource(slot);
        if (item.isEmpty()) return true;
        try (var transfer = Transaction.openRoot()) {
            int count = machine.getAmountAsInt(slot), remaining = count;
            for (var chest : chests) {
                remaining -= chest.insert(item, remaining, transfer);
                if (remaining == 0) break;
            }
            if (remaining != 0 || machine.extract(slot, item, count, transfer) != count) return false;
            transfer.commit();
            return true;
        }
    }

    private boolean supply(ProcessorBlockEntity.Need need, TransactionContext batch) {
        var available = supplies(need.accepts());
        var slots = new ArrayList<Integer>();
        // Top up matching stacks first, then use empty slots for the largest remaining variants.
        for (int slot = need.firstSlot(); slot < need.endSlot(); slot++) {
            var stored = machine.getResource(slot);
            if (stored.isEmpty()) slots.add(slot);
            else if (available.containsKey(stored)) slots.addFirst(slot);
        }
        int remaining = need.count();
        for (int slot : slots) {
            if (available.isEmpty()) break;
            var item = machine.getResource(slot);
            if (item.isEmpty()) item = Collections.max(available.entrySet(), Map.Entry.comparingByValue()).getKey();
            int room = machine.getCapacityAsInt(slot, item) - machine.getAmountAsInt(slot);
            int count = Math.min(remaining, Math.min(room, available.getOrDefault(item, 0)));
            if (count == 0) continue;
            if (!topUp(slot, item, count, batch)) return false;
            remaining -= count;
            if (remaining == 0) return true;
            if (available.merge(item, -count, Integer::sum) == 0) available.remove(item);
        }
        return false;
    }

    private boolean stock(int slot, int count, Predicate<ItemStack> accepts, TransactionContext batch) {
        var stored = machine.getResource(slot);
        int missing = count - machine.getAmountAsInt(slot);
        if (!stored.isEmpty()) return accepts.test(stored.toStack()) && topUp(slot, stored, missing, batch);

        for (var entry : supplies(accepts).entrySet()) {
            if (entry.getValue() >= missing && topUp(slot, entry.getKey(), missing, batch)) return true;
        }
        return false;
    }

    private Map<ItemResource, Integer> supplies(Predicate<ItemStack> accepts) {
        var available = new LinkedHashMap<ItemResource, Integer>();
        for (var chest : chests) {
            for (int i = 0; i < chest.size(); i++) {
                var item = chest.getResource(i);
                if (!item.isEmpty() && accepts.test(item.toStack())) available.merge(item, chest.getAmountAsInt(i), Integer::sum);
            }
        }
        return available;
    }

    private boolean topUp(int slot, ItemResource item, int missing, TransactionContext batch) {
        if (missing <= 0) return true;
        try (var transfer = Transaction.open(batch)) {
            int remaining = missing;
            for (var chest : chests) {
                remaining -= chest.extract(item, remaining, transfer);
                if (remaining == 0) break;
            }
            if (remaining != 0 || machine.insert(slot, item, missing, transfer) != missing) return false;
            transfer.commit();
            return true;
        }
    }
}
