package dev.beatjapgun.power.io;

import static dev.beatjapgun.power.io.ConveyorBeltBlock.*;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.power.PowerGrid;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicLong;
import java.util.function.Consumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.neoforged.neoforge.capabilities.BlockCapabilityCache;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.ResourceHandler;
import net.neoforged.neoforge.transfer.ResourceHandlerUtil;
import net.neoforged.neoforge.transfer.TransferPreconditions;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.transaction.SnapshotJournal;
import net.neoforged.neoforge.transfer.transaction.Transaction;
import net.neoforged.neoforge.transfer.transaction.TransactionContext;
import org.jspecify.annotations.Nullable;

public final class ConveyorBeltEntity extends BlockEntity {
    private static final int LENGTH = 10, GAP = LENGTH / 2;
    private static final AtomicLong IDS = new AtomicLong();

    // Runtime identity survives handoffs, never crosses a save/load boundary.
    private record Parcel(long id, ItemStack stack, int progress, boolean blocked, long moved) {
        static final Codec<Parcel> CODEC = RecordCodecBuilder.create(i -> i.group(
                ItemStack.CODEC.fieldOf("stack").forGetter(Parcel::stack),
                Codec.intRange(0, LENGTH).fieldOf("progress").forGetter(Parcel::progress),
                Codec.BOOL.optionalFieldOf("blocked", false).forGetter(Parcel::blocked)
        ).apply(i, Parcel::create));

        static Parcel create(ItemStack stack, int progress, boolean blocked) {
            return new Parcel(IDS.incrementAndGet(), stack, progress, blocked, Long.MIN_VALUE);
        }

        Parcel at(int distance, boolean waiting, long tick) { return new Parcel(id, stack, distance, waiting, tick); }
    }

    private final List<Parcel> cargo = new ArrayList<>(2);
    final Inlet inlet = new Inlet();
    private @Nullable BlockCapabilityCache<ResourceHandler<ItemResource>, Direction> outlet;
    @Nullable ConveyorBeltEntity next;
    boolean stopped;
    long visited = Long.MIN_VALUE;

    ConveyorBeltEntity(BlockPos pos, BlockState state) { super(ENTITY.get(), pos, state); }

    @Override public void onLoad() {
        super.onLoad();
        if (level instanceof ServerLevel server) PowerGrid.belts(server).attach(this);
    }

    @Override public void setRemoved() {
        if (level instanceof ServerLevel server) PowerGrid.belts(server).detach(this);
        super.setRemoved();
    }

    @Override public void preRemoveSideEffects(BlockPos pos, BlockState state) {
        if (level instanceof ServerLevel server) {
            for (var parcel : cargo) {
                forget(parcel);
                Block.popResource(server, pos, parcel.stack);
            }
            cargo.clear();
        }
        super.preRemoveSideEffects(pos, state);
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        output.store("cargo", Parcel.CODEC.listOf(), cargo);
    }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        cargo.clear();
        for (var parcel : input.read("cargo", Parcel.CODEC.listOf(0, 2)).orElse(List.of())) {
            var stack = parcel.stack;
            stack.limitSize(Math.min(64, stack.getMaxStackSize()));
            cargo.add(parcel);
        }
    }

    boolean empty() { return cargo.isEmpty(); }
    boolean full() { return cargo.size() == 2; }
    BlockPos exit() { return ConveyorBeltBlock.exit(worldPosition, getBlockState()); }

    void refresh(ServerLevel server) {
        var state = getBlockState();
        stopped = ConveyorBeltBlock.stopped(server, worldPosition);
        var updated = state.setValue(SHAPE, shape(server, worldPosition, state));
        if (state != updated) {
            server.setBlock(worldPosition, updated, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
            invalidateCapabilities();
            snapshot(this::send);
        }
    }

    void link(@Nullable ConveyorBeltEntity neighbor) {
        next = neighbor != null && input(neighbor.getBlockState()) == getBlockState().getValue(FACING).getOpposite()
                ? neighbor : null;
        outlet = null;
    }

    void updateSpeed(ServerLevel server, boolean powered) {
        var state = getBlockState();
        var updated = state.setValue(SPEED, stopped ? Speed.STOPPED : powered ? Speed.FAST : Speed.NORMAL);
        if (state == updated) return;
        server.setBlock(worldPosition, updated, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
        snapshot(this::send);
    }

    private BeltMotion motion(Parcel parcel) {
        return new BeltMotion(parcel.id, worldPosition, parcel.stack, parcel.progress,
                parcel.blocked ? 0 : getBlockState().getValue(SPEED).step);
    }

    void snapshot(Consumer<BeltMotion> receiver) {
        for (var parcel : cargo) receiver.accept(motion(parcel));
    }

    private void send(BeltMotion packet) {
        var chunks = ((ServerLevel) level).getChunkSource().chunkMap;
        for (var player : chunks.getPlayers(ChunkPos.containing(worldPosition), false)) packet.sendTo(player);
    }

    private void forget(Parcel parcel) {
        send(new BeltMotion(parcel.id, worldPosition, ItemStack.EMPTY, 0, 0));
    }

    private void changed() {
        level.blockEntityChanged(worldPosition);
        PowerGrid.belts((ServerLevel) level).activityChanged(this);
    }

    private int roomAhead() {
        if (next == null || next.empty()) return LENGTH;
        return Math.min(LENGTH, LENGTH + next.cargo.getLast().progress - GAP);
    }

    void advance(ServerLevel server, long tick, boolean ticking) {
        int step = ticking ? getBlockState().getValue(SPEED).step : 0;
        for (int i = 0; i < cargo.size(); ) {
            var parcel = cargo.get(i);
            if (parcel.moved == tick) break;
            int target = parcel.progress + step;
            int limit = i == 0 ? roomAhead() : cargo.getFirst().progress - GAP;
            int distance = Math.max(parcel.progress, Math.min(target, limit));
            if (step > 0 && distance == LENGTH && i == 0) {
                if (next != null) {
                    if (!next.stopped && !next.full() && limit == LENGTH
                            && server.shouldTickBlocksAt(ChunkPos.pack(next.worldPosition))) {
                        int spare = target - LENGTH;
                        if (!next.empty()) spare = Math.min(spare, next.cargo.getLast().progress - GAP);
                        var moved = parcel.at(spare, false, tick);
                        cargo.removeFirst();
                        next.cargo.add(moved);
                        changed();
                        next.changed();
                        boolean crossed = ChunkPos.pack(worldPosition) != ChunkPos.pack(next.worldPosition);
                        if (crossed) forget(parcel);
                        if (crossed || parcel.blocked || spare != target - LENGTH) next.send(next.motion(moved));
                        continue;
                    }
                } else if (deliver(server, parcel)) {
                    if (cargo.isEmpty() || cargo.getFirst().id != parcel.id) continue;
                    i++;
                    continue;
                }
            }
            boolean blocked = step == 0 || distance < target || distance == LENGTH;
            if (distance != parcel.progress || blocked != parcel.blocked) {
                var moved = parcel.at(distance, blocked, tick);
                cargo.set(i, moved);
                level.blockEntityChanged(worldPosition);
                if (blocked != parcel.blocked || blocked && distance != parcel.progress) send(motion(moved));
            }
            i++;
        }
    }

    private boolean deliver(ServerLevel server, Parcel parcel) {
        if (outlet == null) outlet = BlockCapabilityCache.create(Capabilities.Item.BLOCK, server, exit(),
                getBlockState().getValue(FACING).getOpposite());
        var target = DirectTransfer.handler(outlet, false);
        if (target == null || target instanceof ConveyorBeltEntity.Inlet) return false;
        var stack = parcel.stack;
        try (var transaction = Transaction.openRoot()) {
            int sent = ResourceHandlerUtil.insertStacking(target, ItemResource.of(stack), stack.getCount(), transaction);
            if (sent == 0) return false;
            inlet.updateSnapshots(transaction);
            if (sent == stack.getCount()) cargo.removeFirst();
            else cargo.set(0, new Parcel(parcel.id, stack.copyWithCount(stack.getCount() - sent), LENGTH, true, parcel.moved));
            transaction.commit();
            return true;
        }
    }

    final class Inlet extends SnapshotJournal<List<Parcel>> implements ResourceHandler<ItemResource> {
        @Override public int size() { return 2; }
        @Override public ItemResource getResource(int index) {
            return index < cargo.size() ? ItemResource.of(cargo.get(index).stack) : ItemResource.EMPTY;
        }
        @Override public long getAmountAsLong(int index) {
            return index < cargo.size() ? cargo.get(index).stack.getCount() : 0;
        }
        @Override public long getCapacityAsLong(int index, ItemResource item) {
            return item.isEmpty() ? 64 : Math.min(64, item.getMaxStackSize());
        }
        @Override public boolean isValid(int index, ItemResource item) { return true; }
        @Override public int extract(int index, ItemResource item, int amount, TransactionContext transaction) { return 0; }

        @Override public int insert(int index, ItemResource item, int amount, TransactionContext transaction) {
            TransferPreconditions.checkNonEmptyNonNegative(item, amount);
            if (index != cargo.size() || amount == 0 || isRemoved()) return 0;
            int count = Math.min(amount, getCapacityAsInt(index, item));
            updateSnapshots(transaction);
            cargo.add(Parcel.create(item.toStack(count), 0, false));
            return count;
        }

        @Override protected List<Parcel> createSnapshot() { return List.copyOf(cargo); }

        @Override protected void revertToSnapshot(List<Parcel> before) {
            cargo.clear();
            cargo.addAll(before);
        }

        @Override protected void onRootCommit(List<Parcel> before) {
            changed();
            for (var old : before) if (cargo.stream().noneMatch(p -> p.id == old.id)) forget(old);
            for (var parcel : cargo) if (!before.contains(parcel)) send(motion(parcel));
        }
    }
}
