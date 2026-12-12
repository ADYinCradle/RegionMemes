package dev.beatjapgun.power.io;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.SectionPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.AbstractFurnaceBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.HopperBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.ChestType;
import net.neoforged.neoforge.capabilities.BlockCapabilityCache;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.ResourceHandler;
import net.neoforged.neoforge.transfer.ResourceHandlerUtil;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.item.WorldlyContainerWrapper;
import org.jspecify.annotations.Nullable;

final class DirectTransfer {
    private record Port(Direction side, WorldlyContainerWrapper local,
                        BlockCapabilityCache<ResourceHandler<ItemResource>, Direction> neighbor) {}

    private final MachineIO machine;
    private final List<Port> ports = new ArrayList<>(6);
    private long nextPush, nextPull;
    private boolean blocked;

    DirectTransfer(ServerLevel level, BlockPos pos, MachineIO machine) {
        this.machine = machine;
        long now = level.getGameTime();
        nextPush = nextPull = now + Math.floorMod(pos.hashCode() - now, DirectTransferConfig.INTERVAL.get());
        for (var side : Direction.values()) {
            var cache = BlockCapabilityCache.create(Capabilities.Item.BLOCK, level, pos.relative(side), side.getOpposite());
            ports.add(new Port(side, new WorldlyContainerWrapper(machine, side), cache));
        }
    }

    void tick(long now) {
        if (now < nextPush && now < nextPull) return;
        int interval = DirectTransferConfig.INTERVAL.get();
        if (now >= nextPush) {
            boolean failed = pushBlocked();
            nextPush = now + (failed && blocked ? Math.max(interval, DirectTransferConfig.RETRY.get()) : interval);
            blocked = failed;
        }
        if (now >= nextPull) {
            nextPull = now + interval;
            pull();
        }
    }

    // Try all downstream machines before sending a product back to a supply chest.
    private boolean pushBlocked() {
        record Delivery(WorldlyContainerWrapper from, ResourceHandler<ItemResource> to, ItemStack stack) {}
        var storage = new ArrayList<Delivery>();
        boolean pending = false;
        for (int slot : machine.itemFaces().slots(FaceMode.OUTPUT)) {
            var stack = machine.getItem(slot);
            if (stack.isEmpty()) continue;
            for (var port : ports) {
                if (!machine.canTakeItemThroughFace(slot, stack, port.side)) continue;
                pending = true;
                var neighbor = port.neighbor;
                var target = handler(neighbor, false);
                if (target == null) continue;
                if (neighbor.level().getBlockEntity(neighbor.pos()) instanceof MachineIO other) {
                    if (move(port.local, target, ItemResource.of(stack), room(other, neighbor.context(), stack))) return false;
                } else {
                    storage.add(new Delivery(port.local, target, stack));
                }
            }
        }
        for (var delivery : storage) {
            var stack = delivery.stack();
            if (move(delivery.from(), delivery.to(), ItemResource.of(stack), stack.getMaxStackSize())) return false;
        }
        return pending;
    }

    private void pull() {
        for (var port : ports) {
            if (!machine.itemFaces().mode(port.side).canInsert()) continue;
            var neighbor = port.neighbor;
            var source = handler(neighbor, true);
            if (source == null || neighbor.level().getBlockEntity(neighbor.pos()) instanceof MachineIO) continue;
            for (int slot = 0; slot < source.size(); slot++) {
                var item = source.getResource(slot);
                if (!item.isEmpty() && move(source, port.local, item, room(machine, port.side, item.toStack()))) return;
            }
        }
    }

    private static @Nullable ResourceHandler<ItemResource> handler(
            BlockCapabilityCache<ResourceHandler<ItemResource>, Direction> neighbor, boolean pulling) {
        var state = loadedState(neighbor.level(), neighbor.pos());
        return state != null && allows(state, neighbor.context(), pulling) ? neighbor.getCapability() : null;
    }

    static @Nullable BlockState loadedState(ServerLevel level, BlockPos pos) {
        var chunk = level.getChunkSource().getChunkNow(SectionPos.blockToSectionCoord(pos.getX()),
                SectionPos.blockToSectionCoord(pos.getZ()));
        if (chunk == null) return null;
        var state = chunk.getBlockState(pos);
        // The vanilla chest provider looks up the other half while constructing its wrapper.
        if (state.getBlock() instanceof ChestBlock && state.getValue(ChestBlock.TYPE) != ChestType.SINGLE
                && !level.isLoaded(ChestBlock.getConnectedBlockPos(pos, state))) return null;
        return state;
    }

    static boolean allows(BlockState state, Direction face, boolean pulling) {
        if (state.getBlock() instanceof HopperBlock) return !pulling && state.getValue(HopperBlock.FACING) != face;
        return !pulling || !(state.getBlock() instanceof AbstractFurnaceBlock || state.is(Blocks.BREWING_STAND)
                || state.is(Blocks.CRAFTER) || state.is(Blocks.COMPOSTER));
    }

    static int room(MachineIO machine, Direction side, ItemStack stack) {
        int capacity = machine.getMaxStackSize(stack);
        int empty = 0;
        for (int slot : machine.getSlotsForFace(side)) {
            var stored = machine.getItem(slot);
            if (stored.isEmpty()) {
                if (empty == 0 && machine.canPlaceItemThroughFace(slot, stack, side) && machine.needsInput(slot, stack))
                    empty = capacity;
            } else if (stored.getCount() < capacity && ItemStack.isSameItemSameComponents(stored, stack)
                    && machine.canPlaceItemThroughFace(slot, stack, side)) {
                return capacity - stored.getCount();
            }
        }
        return empty;
    }

    private static boolean move(ResourceHandler<ItemResource> from, ResourceHandler<ItemResource> to,
            ItemResource item, int room) {
        if (room == 0) return false;
        int limit = Math.min(room, DirectTransferConfig.BATCH.get());
        return ResourceHandlerUtil.moveFirstStacking(from, to, item::equals, limit, null) != null;
    }
}
