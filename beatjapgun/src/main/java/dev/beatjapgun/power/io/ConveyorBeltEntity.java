package dev.beatjapgun.power.io;

import static dev.beatjapgun.power.io.ConveyorBeltBlock.*;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.power.CargoDisplay;
import dev.beatjapgun.power.PowerGrid;
import dev.beatjapgun.power.io.SortingBeltBlock.Route;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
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

public class ConveyorBeltEntity extends BlockEntity {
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
    List<Exit> exits = List.of();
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
    Route route() { return Route.STRAIGHT; }

    void refresh(ServerLevel server) {
        var state = getBlockState();
        stopped = ConveyorBeltBlock.stopped(server, worldPosition);
        if (!state.hasProperty(SHAPE)) return;
        var updated = state.setValue(SHAPE, shape(server, worldPosition, state));
        if (state != updated) {
            server.setBlock(worldPosition, updated, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
            invalidateCapabilities();
            snapshot(this::send);
        }
    }

    static final class Exit {
        final BlockPos pos;
        final Direction face;
        final @Nullable ConveyorBeltEntity next;
        private @Nullable BlockCapabilityCache<ResourceHandler<ItemResource>, Direction> outlet;

        Exit(Map<BlockPos, ConveyorBeltEntity> loaded, BlockPos pos, Direction direction) {
            this.pos = pos;
            face = direction.getOpposite();
            var neighbor = loaded.get(pos);
            next = neighbor != null && input(neighbor.getBlockState()) == face ? neighbor : null;
        }

        @Nullable ResourceHandler<ItemResource> target(ServerLevel level) {
            if (outlet == null) outlet = BlockCapabilityCache.create(Capabilities.Item.BLOCK, level, pos, face);
            return DirectTransfer.handler(outlet, false);
        }
    }

    void link(Map<BlockPos, ConveyorBeltEntity> loaded) {
        var state = getBlockState();
        var facing = state.getValue(FACING);
        var front = new Exit(loaded, exit(worldPosition, state), facing);
        if (this instanceof SortingBeltEntity) {
            var left = facing.getCounterClockWise();
            var right = facing.getClockWise();
            exits = List.of(front, new Exit(loaded, worldPosition.relative(left), left),
                    new Exit(loaded, worldPosition.relative(right), right));
        } else exits = List.of(front);
    }

    private Exit output() {
        return switch (route()) {
            case LEFT -> exits.get(1);
            case RIGHT -> exits.get(2);
            default -> exits.getFirst();
        };
    }

    @Nullable ConveyorBeltEntity next() { return route() == Route.PENDING ? null : output().next; }

    int step(ConveyorConfig config) { return config.step(getBlockState().getValue(SPEED)); }

    void updateSpeed(ServerLevel server, boolean powered) {
        var state = getBlockState();
        var updated = state.setValue(SPEED, stopped ? Speed.STOPPED : powered ? Speed.FAST : Speed.NORMAL);
        if (state == updated) return;
        server.setBlock(worldPosition, updated, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
        // advance reports stops and restarts when the parcel's blocked flag changes.
        if (!stopped) notifySpeed();
    }

    void notifySpeed() {
        for (var parcel : cargo) if (!parcel.blocked) send(motion(parcel));
    }

    private BeltMotion motion(Parcel parcel) {
        return new BeltMotion(parcel.id, worldPosition, CargoDisplay.stack(parcel.stack), parcel.progress,
                parcel.blocked ? 0 : step(PowerGrid.belts((ServerLevel) level).config),
                this instanceof SortingBeltEntity && parcel != cargo.getFirst() ? Route.PENDING : route());
    }

    void snapshot(Consumer<BeltMotion> receiver) {
        for (var parcel : cargo) receiver.accept(motion(parcel));
    }

    private void send(BeltMotion packet) {
        var chunks = ((ServerLevel) level).getChunkSource().chunkMap;
        for (var player : chunks.getPlayers(ChunkPos.containing(worldPosition), false)) packet.sendTo(player);
    }

    private void forget(Parcel parcel) {
        send(new BeltMotion(parcel.id, worldPosition, ItemStack.EMPTY, 0, 0, Route.STRAIGHT));
    }

    private void changed() {
        level.blockEntityChanged(worldPosition);
        PowerGrid.belts((ServerLevel) level).activityChanged(this);
    }

    private int roomAhead(@Nullable ConveyorBeltEntity next) {
        if (next == null || next.empty()) return LENGTH;
        return Math.min(LENGTH, LENGTH + next.cargo.getLast().progress - GAP);
    }

    void advance(ServerLevel server, long tick, int step) {
        for (int i = 0; i < cargo.size(); ) {
            var parcel = cargo.get(i);
            if (parcel.moved == tick) break;
            int target = parcel.progress + step;
            boolean deciding = i == 0 && step > 0 && target >= GAP
                    && this instanceof SortingBeltEntity sorter && sorter.choose(parcel.stack);
            var next = i == 0 ? next() : null;
            int limit = i == 0 ? roomAhead(next) : cargo.getFirst().progress - GAP;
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
                        if (this instanceof SortingBeltEntity sorter) sorter.shipped(server);
                        changed();
                        next.changed();
                        boolean crossed = ChunkPos.pack(worldPosition) != ChunkPos.pack(next.worldPosition);
                        if (crossed) forget(parcel);
                        if (crossed || parcel.blocked || spare != target - LENGTH) next.send(next.motion(moved));
                        continue;
                    }
                } else {
                    int sent = deliver(server, parcel);
                    if (sent > 0) {
                        if (sent < parcel.stack.getCount()) i++;
                        else if (this instanceof SortingBeltEntity sorter) sorter.shipped(server);
                        continue;
                    }
                }
            }
            boolean blocked = step == 0 || distance < target || distance == LENGTH;
            if (deciding || distance != parcel.progress || blocked != parcel.blocked) {
                var moved = parcel.at(distance, blocked, tick);
                cargo.set(i, moved);
                level.blockEntityChanged(worldPosition);
                if (deciding || blocked != parcel.blocked || blocked && distance != parcel.progress) send(motion(moved));
            }
            i++;
        }
    }

    private int deliver(ServerLevel server, Parcel parcel) {
        var target = output().target(server);
        if (target == null || target instanceof ConveyorBeltEntity.Inlet) return 0;
        var stack = parcel.stack;
        try (var transaction = Transaction.openRoot()) {
            int sent = ResourceHandlerUtil.insertStacking(target, ItemResource.of(stack), stack.getCount(), transaction);
            if (sent == 0) return 0;
            inlet.updateSnapshots(transaction);
            if (sent == stack.getCount()) cargo.removeFirst();
            else cargo.set(0, new Parcel(parcel.id, stack.copyWithCount(stack.getCount() - sent), LENGTH, true, parcel.moved));
            transaction.commit();
            return sent;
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
            // A loader may forward a belt delivery into another active line during this pass.
            long moved = Long.MIN_VALUE;
            var config = ConveyorConfig.current;
            if (level instanceof ServerLevel server) {
                var lines = PowerGrid.belts(server);
                moved = lines.advancing;
                config = lines.config;
            }
            // Keep the fraction of a step left when the previous parcel cleared the inlet.
            int offset = empty() ? 0 : cargo.getLast().progress - GAP;
            int step = step(config);
            int start = offset > 0 && offset < step ? offset : 0;
            // A stopped inlet already reports zero speed on commit.
            cargo.add(new Parcel(IDS.incrementAndGet(), item.toStack(count), start, step == 0, moved));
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
