package dev.beatjapgun.power.io;

import java.util.function.ToIntBiFunction;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.capabilities.BlockCapabilityCache;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.RangedResourceHandler;
import net.neoforged.neoforge.transfer.ResourceHandler;
import net.neoforged.neoforge.transfer.ResourceHandlerUtil;
import net.neoforged.neoforge.transfer.TransferPreconditions;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.transaction.SnapshotJournal;
import net.neoforged.neoforge.transfer.transaction.Transaction;
import net.neoforged.neoforge.transfer.transaction.TransactionContext;
import org.jspecify.annotations.Nullable;

final class BeltLoaderPort extends SnapshotJournal<Long> implements ResourceHandler<ItemResource> {
    private final BeltLoaderBlockEntity loader;
    private final BlockCapabilityCache<ResourceHandler<ItemResource>, Direction> back, front;

    BeltLoaderPort(BeltLoaderBlockEntity loader, ServerLevel level, Direction facing) {
        this.loader = loader;
        var pos = loader.getBlockPos();
        back = BlockCapabilityCache.create(Capabilities.Item.BLOCK, level, pos.relative(facing.getOpposite()), facing);
        front = BlockCapabilityCache.create(Capabilities.Item.BLOCK, level, pos.relative(facing), facing.getOpposite());
    }

    void pull() {
        transfer(null, (target, tx) -> {
            var neighbor = DirectTransfer.loadedNeighbor(back.level(), back.pos());
            // A belt delivers at its exit. Only pull from actual inventories behind the loader.
            if (neighbor == null || neighbor.state().getBlock() instanceof ConveyorBeltBlock) return 0;
            var source = neighbor.handler(back);
            if (source == null) return 0;
            for (int i = 0; i < source.size(); i++) {
                var item = source.getResource(i);
                if (item.isEmpty() || !matches(item)) continue;
                var slot = RangedResourceHandler.ofSingleIndex(source, i);
                int moved = ResourceHandlerUtil.move(slot, target, item::equals, item.getMaxStackSize(), tx);
                if (moved > 0) return moved;
            }
            return 0;
        });
    }

    private boolean matches(ItemResource item) {
        return loader.sample().isEmpty() || item.is(loader.sample().getItem());
    }

    private boolean coolingDown(long now) { return now < loader.nextTransfer; }
    private boolean stopped() { return ConveyorBeltBlock.stopped(front.level(), loader.getBlockPos()); }

    TransferStatus inspect(ItemStack stack) {
        if (!matches(ItemResource.of(stack))) return TransferStatus.REJECTED;
        if (coolingDown(front.level().getGameTime())) return TransferStatus.LOADER_COOLDOWN;
        if (stopped()) return TransferStatus.LOADER_PAUSED;
        return TransferStatus.outlet(front, stack);
    }

    private int transfer(@Nullable TransactionContext parent,
            ToIntBiFunction<ResourceHandler<ItemResource>, TransactionContext> operation) {
        long now = front.level().getGameTime();
        if (coolingDown(now) || stopped()) return 0;
        var target = DirectTransfer.handler(front, false);
        if (target == null) return 0;
        try (var tx = Transaction.open(parent)) {
            // Reserve before forwarding. Rejection and outer rollback both release the interval.
            updateSnapshots(tx);
            loader.nextTransfer = now + ConveyorConfig.current.loaderInterval();
            int moved = operation.applyAsInt(target, tx);
            if (moved > 0) tx.commit();
            return moved;
        }
    }

    @Override protected Long createSnapshot() { return loader.nextTransfer; }
    @Override protected void revertToSnapshot(Long snapshot) { loader.nextTransfer = snapshot; }
    @Override protected void onRootCommit(Long original) { loader.setChanged(); }

    // One insert-only index. Neither the sample nor the destination is exposed as inventory.
    @Override public int size() { return 1; }
    @Override public ItemResource getResource(int index) { return ItemResource.EMPTY; }
    @Override public long getAmountAsLong(int index) { return 0; }
    @Override public boolean isValid(int index, ItemResource item) { return matches(item); }

    @Override public long getCapacityAsLong(int index, ItemResource item) {
        if (item.isEmpty()) return Item.ABSOLUTE_MAX_STACK_SIZE;
        return matches(item) ? item.getMaxStackSize() : 0;
    }

    @Override public int insert(int index, ItemResource item, int amount, TransactionContext tx) {
        TransferPreconditions.checkNonEmptyNonNegative(item, amount);
        if (amount == 0 || !matches(item)) return 0;
        return transfer(tx, (target, inner) -> target.insert(item, Math.min(amount, item.getMaxStackSize()), inner));
    }

    @Override public int extract(int index, ItemResource item, int amount, TransactionContext tx) { return 0; }
}
