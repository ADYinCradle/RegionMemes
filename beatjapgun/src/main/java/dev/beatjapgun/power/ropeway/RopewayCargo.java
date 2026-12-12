package dev.beatjapgun.power.ropeway;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import dev.beatjapgun.power.io.RopewayPorts;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.transfer.ResourceHandlerUtil;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.transaction.SnapshotJournal;
import net.neoforged.neoforge.transfer.transaction.Transaction;
import net.neoforged.neoforge.transfer.transaction.TransactionContext;
import org.jspecify.annotations.Nullable;

/** One directed line. Only the endpoints interact with the world. */
public final class RopewayCargo {
    private static final int INTERVAL = 20, MAX_STACK = 64;
    private static final double SPACING = 6;
    public static final double SPEED = 0.3, GAP_TICKS = SPACING / SPEED;

    public record Bucket(ItemResource item, int count, double travelTicks) {
        private static final Codec<Bucket> CODEC = RecordCodecBuilder.create(i -> i.group(
                ItemStack.CODEC.validate(ItemStack::validateStrict).fieldOf("stack").forGetter(Bucket::stack),
                Codec.DOUBLE.fieldOf("travel").forGetter(Bucket::travelTicks)
        ).apply(i, (stack, ticks) -> new Bucket(ItemResource.of(stack), stack.getCount(), ticks)));

        public double distance() { return travelTicks * SPEED; }
        public ItemStack stack() { return item.toStack(count); }
    }

    private record State(List<Bucket> buckets, int cooldown) {}

    private final double endTicks;
    private final List<Bucket> buckets = new ArrayList<>();
    private int cooldown;

    public RopewayCargo(RopewayPath path) {
        // Keep the fractional last step so a queue at the station still has six full blocks between buckets.
        endTicks = path.length() / SPEED;
    }

    public List<Bucket> buckets() { return Collections.unmodifiableList(buckets); }
    public int cooldown() { return cooldown; }

    private State snapshot() { return new State(List.copyOf(buckets), cooldown); }

    private void restore(State state) {
        buckets.clear();
        buckets.addAll(state.buckets);
        cooldown = state.cooldown;
    }

    private final SnapshotJournal<State> journal = new SnapshotJournal<>() {
        @Override protected State createSnapshot() { return snapshot(); }
        @Override protected void revertToSnapshot(State state) { restore(state); }
    };

    /** Use the same validated path on both sides of the save boundary. */
    public static Codec<RopewayCargo> codec(RopewayPath path) {
        int capacity = 1 + (int) (path.length() / SPACING);
        Codec<State> codec = RecordCodecBuilder.create(i -> i.group(
                Bucket.CODEC.listOf(0, capacity).fieldOf("buckets").forGetter(State::buckets),
                Codec.intRange(0, INTERVAL).fieldOf("cooldown").forGetter(State::cooldown)
        ).apply(i, State::new));
        return codec.comapFlatMap(state -> {
            var cargo = new RopewayCargo(path);
            double limit = cargo.endTicks;
            for (var bucket : state.buckets) {
                if (bucket.count > MAX_STACK)
                    return DataResult.error(() -> "Invalid ropeway stack");
                if (!(bucket.travelTicks >= 0 && bucket.travelTicks <= limit))
                    return DataResult.error(() -> "Invalid ropeway position or spacing");
                limit = bucket.travelTicks - GAP_TICKS;
            }
            cargo.restore(state);
            return DataResult.success(cargo);
        }, RopewayCargo::snapshot);
    }

    /** Call once per active server tick. Mark the line dirty on true after the outer transaction commits. */
    public boolean tick(RopewayPorts ports, @Nullable TransactionContext parent) {
        if (parent != null) journal.updateSnapshots(parent);
        boolean changed = cooldown > 0;
        if (changed) cooldown--;

        double limit = endTicks;
        for (int i = 0; i < buckets.size(); ) {
            var bucket = buckets.get(i);
            double ticks = Math.min(bucket.travelTicks + 1, limit);
            int sent = ticks == endTicks ? deliver(ports, bucket, parent) : 0;
            if (sent == bucket.count) {
                buckets.removeFirst();
                changed = true;
                continue;
            }
            if (sent > 0 || ticks != bucket.travelTicks) {
                buckets.set(i, new Bucket(bucket.item, bucket.count - sent, ticks));
                changed = true;
            }
            limit = ticks - GAP_TICKS;
            i++;
        }
        if (cooldown == 0 && limit >= 0 && dispatch(ports, parent)) return true;
        return changed;
    }

    private boolean dispatch(RopewayPorts ports, @Nullable TransactionContext parent) {
        var source = ports.source();
        if (source == null) return false;
        for (int slot = 0; slot < source.size(); slot++) {
            var item = source.getResource(slot);
            if (item.isEmpty()) continue;
            try (var tx = Transaction.open(parent)) {
                int taken = source.extract(slot, item, Math.min(MAX_STACK, item.getMaxStackSize()), tx);
                if (taken == 0) continue;
                tx.commit();
                buckets.add(new Bucket(item, taken, 0));
                cooldown = INTERVAL;
                return true;
            }
        }
        return false;
    }

    private static int deliver(RopewayPorts ports, Bucket bucket, @Nullable TransactionContext parent) {
        var target = ports.target();
        if (target == null) return 0;
        try (var tx = Transaction.open(parent)) {
            int sent = ResourceHandlerUtil.insertStacking(target, bucket.item, bucket.count, tx);
            if (sent > 0) tx.commit();
            return sent;
        }
    }

    /** Transfer ownership to the caller when removing the line. */
    public List<ItemStack> drain() {
        var remaining = buckets.stream().map(Bucket::stack).toList();
        buckets.clear();
        cooldown = 0;
        return remaining;
    }
}
