package dev.beatjapgun.power.generator;

import dev.beatjapgun.power.io.ItemFaces;
import dev.beatjapgun.power.io.MachineIO;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.NonNullList;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Container;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public final class FuelGeneratorBlockEntity extends GeneratorBlockEntity implements MachineIO {
    public static final int FUEL = 0, EMPTY_BUCKET = 1, TANK = 2000;
    private static final int BUCKET = 1000, WATER_COST = 100;
    private static final int[] INPUT = {FUEL}, OUTPUT = {EMPTY_BUCKET}, NONE = {};
    private final ItemFaces faces;
    private final NonNullList<ItemStack> items;
    private int remainingFE, water;
    private long nextRefill;

    FuelGeneratorBlockEntity(BlockPos pos, BlockState state) {
        super(GeneratorBlock.FUEL_ENTITY.get(), pos, state);
        faces = new ItemFaces(this, INPUT, kind == GeneratorKind.DIESEL ? OUTPUT : NONE, INPUT);
        items = NonNullList.withSize(kind.slots(), ItemStack.EMPTY);
    }

    @Override protected void tickMachine(ServerLevel level, BlockState state) {
        if (!allowsEnergyOutput(level)) {
            setActive(level, false);
            return;
        }
        if (kind == GeneratorKind.STEAM && water < TANK && level.getGameTime() >= nextRefill) {
            nextRefill = level.getGameTime() + 20;
            refill(level);
        }
        if (energyStorage().getAmountAsInt() == CAPACITY || (remainingFE == 0 && !ignite())) {
            setActive(level, false);
            return;
        }
        // A partial last tick must leave the unused fraction of the fuel intact.
        remainingFE -= produce(Math.min(kind.output, remainingFE));
        setActive(level, true);
    }

    private boolean ignite() {
        var fuel = getItem(FUEL);
        if (!kind.accepts(fuel)) return false;
        if (kind == GeneratorKind.STEAM) {
            if (water < WATER_COST) return false;
            water -= WATER_COST;
        } else if (kind == GeneratorKind.DIESEL) {
            var output = getItem(EMPTY_BUCKET);
            var bucket = new ItemStack(Items.BUCKET);
            if (output.isEmpty()) items.set(EMPTY_BUCKET, bucket);
            else if (ItemStack.isSameItemSameComponents(output, bucket) && output.getCount() < getMaxStackSize(bucket))
                output.grow(1);
            else return false;
        }
        fuel.shrink(1);
        remainingFE = kind.output * kind.burnTicks;
        return true;
    }

    private void refill(ServerLevel level) {
        for (var side : Direction.values()) {
            var pos = worldPosition.relative(side);
            var chunk = loadedChunk(level, pos);
            if (chunk == null) continue;
            var state = chunk.getBlockState(pos);
            if (state.is(Blocks.WATER) && state.getFluidState().isSource()) {
                water = TANK;
                setChanged();
                return;
            }
        }
    }

    boolean fillBucket() {
        if (water + BUCKET > TANK) return false;
        water += BUCKET;
        setChanged();
        return true;
    }

    public int water() { return water; }
    public int fuelTicks() { return Math.ceilDiv(remainingFE, kind.output); }

    @Override int comparatorSignal() { return Math.ceilDiv(15 * remainingFE, kind.output * kind.burnTicks); }

    @Override public ItemFaces itemFaces() { return faces; }
    @Override public boolean canOpen(Player player) { return true; }

    @Override public boolean canPlaceItem(int slot, ItemStack stack) { return slot == FUEL && kind.accepts(stack); }

    @Override public int getContainerSize() { return items.size(); }
    @Override public boolean isEmpty() { return items.stream().allMatch(ItemStack::isEmpty); }
    @Override public ItemStack getItem(int slot) { return items.get(slot); }
    @Override public void clearContent() { items.clear(); }
    @Override public boolean stillValid(Player player) { return Container.stillValidBlockEntity(this, player); }

    @Override public ItemStack removeItem(int slot, int count) {
        var stack = ContainerHelper.removeItem(items, slot, count);
        if (!stack.isEmpty()) setChanged();
        return stack;
    }

    @Override public ItemStack removeItemNoUpdate(int slot) { return ContainerHelper.takeItem(items, slot); }

    @Override public void setItem(int slot, ItemStack stack) {
        stack.limitSize(getMaxStackSize(stack));
        items.set(slot, stack);
        setChanged();
    }

    @Override public ClientboundBlockEntityDataPacket getUpdatePacket() {
        return ClientboundBlockEntityDataPacket.create(this);
    }

    @Override public CompoundTag getUpdateTag(HolderLookup.Provider registries) { return faces.updateTag(); }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        faces.load(input);
        items.clear();
        ContainerHelper.loadAllItems(input, items);
        remainingFE = Math.clamp(input.getIntOr("remaining_fuel_fe", 0), 0, kind.output * kind.burnTicks);
        water = Math.clamp(input.getIntOr("water", 0), 0, TANK);
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        faces.save(output);
        ContainerHelper.saveAllItems(output, items);
        output.putInt("remaining_fuel_fe", remainingFE);
        if (kind == GeneratorKind.STEAM) output.putInt("water", water);
    }
}
