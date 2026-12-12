package dev.beatjapgun.power.processor;

import dev.beatjapgun.industry.PoweredContainerBlockEntity;
import dev.beatjapgun.power.io.ItemFaces;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Predicate;
import java.util.stream.IntStream;
import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import org.jspecify.annotations.Nullable;

public final class ProcessorBlockEntity extends PoweredContainerBlockEntity {
    public static final int BUCKET_MB = 1000;
    public final ProcessorKind kind;
    private final ItemFaces faces;
    private final int[] costs;
    private @Nullable ProcessorRecipe running;
    private int progress;

    ProcessorBlockEntity(BlockPos pos, BlockState state) {
        this(pos, state, ((ProcessorBlock) state.getBlock()).kind);
    }

    private ProcessorBlockEntity(BlockPos pos, BlockState state, ProcessorKind kind) {
        super(ProcessorBlock.ENTITY.get(), pos, state, kind.output + 1, kind.capacity, kind.fePerTick);
        this.kind = kind;
        faces = new ItemFaces(this, IntStream.range(0, kind.output).toArray(), new int[]{kind.output});
        costs = new int[kind.output];
    }

    private @Nullable ProcessorRecipe plan() {
        for (var recipe : kind.recipes()) if (recipe.plan(this, costs, null)) return recipe;
        return null;
    }

    public record Need(int firstSlot, int endSlot, int count, Predicate<ItemStack> accepts) {}
    public record LoadPlan(ItemStack result, List<Need> missing) {}

    private boolean hasPower() { return energyStorage().getAmountAsInt() >= kind.fePerTick; }

    /** Candidate batches after unloading. Leave a complete batch to the machine, even between ticks. */
    public List<LoadPlan> loadingPlans() {
        if (!hasPower() || level.hasNeighborSignal(worldPosition)) return List.of();
        return materialPlans();
    }

    @Override public boolean needsInput(int slot, ItemStack stack) {
        for (var plan : materialPlans()) {
            for (var need : plan.missing()) {
                if (slot < need.firstSlot() || slot >= need.endSlot() || !need.accepts().test(stack)) continue;
                // The two refinery slots may combine variants of one feed, not different recipes.
                if (kind == ProcessorKind.OIL_REFINERY && slot != ProcessorKind.WATER) {
                    var other = getItem(1 - slot);
                    if (!other.isEmpty() && !need.accepts().test(other)) continue;
                }
                return true;
            }
        }
        return false;
    }

    private List<LoadPlan> materialPlans() {
        var plans = new ArrayList<LoadPlan>();
        for (var recipe : kind.recipes()) {
            var missing = new ArrayList<Need>();
            if (!recipe.plan(this, costs, missing)) continue;
            if (missing.isEmpty()) return List.of();
            var result = recipe.result().get();
            if (!result.isEmpty()) plans.add(new LoadPlan(result, missing));
        }
        return plans;
    }

    private ItemStack workResult(ServerLevel level, @Nullable ProcessorRecipe recipe) {
        if (recipe == null || level.hasNeighborSignal(worldPosition)) return ItemStack.EMPTY;
        var result = recipe.result().get();
        var output = getItem(kind.output);
        if (!output.isEmpty() && !ItemStack.isSameItemSameComponents(output, result)) return ItemStack.EMPTY;
        return output.getCount() + result.getCount() <= getMaxStackSize(result) ? result : ItemStack.EMPTY;
    }

    /** Whether the server can perform a paid work tick with the current inventory. */
    public boolean canWork() {
        return level instanceof ServerLevel server && !isRemoved() && !isDamaged()
                && hasPower() && !workResult(server, plan()).isEmpty();
    }

    @Override protected void tickMachine(ServerLevel level, BlockState state) {
        var recipe = plan();
        if (running != null && running != recipe) {
            running = null;
            progress = 0;
            setChanged();
        }
        var result = workResult(level, recipe);
        boolean active = !result.isEmpty() && consumeEnergy(kind.fePerTick);
        if (active) {
            running = recipe;
            if (++progress == kind.ticks) {
                for (int i = 0; i < costs.length; i++) if (costs[i] > 0) getItem(i).shrink(costs[i]);
                var output = getItem(kind.output);
                if (output.isEmpty()) items.set(kind.output, result);
                else output.grow(result.getCount());
                running = null;
                progress = 0;
                setChanged();
            }
        }
        setActive(level, active);
    }

    public int progress() { return progress; }

    int oil() {
        return kind == ProcessorKind.OIL_REFINERY && getItem(kind.output).is(ProcessorRecipe.DIESEL) ? BUCKET_MB : 0;
    }

    int comparatorSignal() {
        return kind == ProcessorKind.OIL_REFINERY ? 15 * oil() / BUCKET_MB : Math.ceilDiv(15 * progress, kind.ticks);
    }

    @Override public ItemFaces itemFaces() { return faces; }

    @Override public boolean canPlaceItem(int slot, ItemStack stack) { return kind.accepts(slot, stack); }

    @Override protected ProcessorMenu createMenu(int id, Inventory inventory) {
        return new ProcessorMenu(id, inventory, this);
    }

    @Override public void writeClientSideData(AbstractContainerMenu menu, RegistryFriendlyByteBuf buffer) {
        buffer.writeEnum(kind);
    }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        progress = Math.clamp(input.getIntOr("progress", 0), 0, kind.ticks - 1);
        running = progress > 0 ? plan() : null;
        if (running == null || !running.id().equals(input.getStringOr("recipe", ""))) {
            running = null;
            progress = 0;
        }
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        if (running != null) {
            output.putString("recipe", running.id());
            output.putInt("progress", progress);
        }
    }
}
