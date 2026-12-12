package dev.beatjapgun.industry;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.DiodeBlock;
import net.minecraft.world.level.block.RedstoneWireBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;

public final class AmmoPressBlockEntity extends PoweredContainerBlockEntity {
    public static final int CASES = 0, POWDER = 1, METAL = 2, OUTPUT = 3;
    private static final int COOLDOWN = 20;
    private static final int[] INPUT_SLOTS = {CASES, POWDER, METAL}, OUTPUT_SLOTS = {OUTPUT}, NO_SLOTS = {};

    private AmmoPressBatch batch = AmmoPressBatch.RIFLE;
    private int progress;
    private long readyAt;
    private boolean powered;
    private boolean checkPowerOnTick = true;

    AmmoPressBlockEntity(BlockPos pos, BlockState state) {
        super(AmmoPressBlock.BLOCK_ENTITY.get(), pos, state, OUTPUT + 1, AmmoPressBatch.capacity(), AmmoPressBatch.maxInput());
    }

    @Override protected AmmoPressMenu createMenu(int id, Inventory inventory) { return new AmmoPressMenu(id, inventory, this); }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        batch = AmmoPressBatch.fromSave(input.getStringOr("caliber", ""));
        progress = Math.clamp(input.getIntOr("progress", 0), 0, batch.ticks() - 1);
        readyAt = input.getLongOr("ready_at", 0);
        powered = input.getBooleanOr("powered", false);
        checkPowerOnTick = true;
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        output.putString("caliber", batch.ammo.identifier().getPath());
        output.putInt("progress", progress);
        output.putLong("ready_at", readyAt);
        output.putBoolean("powered", powered);
    }

    @Override public void onLoad() {
        super.onLoad();
        checkPowerOnTick = true;
    }

    @Override protected void tickMachine(ServerLevel level, BlockState state) {
        if (checkPowerOnTick) {
            checkPowerOnTick = false;
            updatePower(level);
        }
        if (hasMaterials()) {
            var result = batch.result();
            if (fits(result) && consumeEnergy(batch.fePerTick()) && ++progress == batch.ticks()) {
                finish(level, result);
                return;
            }
        }
        if (state.getValue(AmmoPressBlock.PRESSED) && (level.getGameTime() >= readyAt || progress == batch.ticks() / 2)) {
            setPressed(level, false);
        }
    }

    void updatePower(ServerLevel level) {
        boolean signal = level.hasNeighborSignal(worldPosition);
        if (signal == powered) return;
        powered = signal;
        if (!signal || !tryPress()) setChanged();
    }

    private void setPressed(ServerLevel level, boolean pressed) {
        level.setBlock(worldPosition, getBlockState().setValue(AmmoPressBlock.PRESSED, pressed), Block.UPDATE_CLIENTS);
    }

    AmmoPressBatch batch() { return batch; }
    int progress() { return progress; }
    boolean hasMotorPower() { return energyStorage().getAmountAsInt() >= batch.fePerTick(); }

    boolean select(AmmoPressBatch selected) {
        if (isDamaged()) return false;
        if (batch != selected) {
            batch = selected;
            progress = 0;
            setChanged();
        }
        return true;
    }

    AmmoPressMenu.ManualState manualState() {
        return manualState((ServerLevel) level, batch.result());
    }

    private AmmoPressMenu.ManualState manualState(ServerLevel server, ItemStack result) {
        if (isDamaged()) return AmmoPressMenu.ManualState.DAMAGED;
        boolean automatic = hasMotorPower();
        if (!automatic && batch.electricOnly) return AmmoPressMenu.ManualState.NO_POWER;
        if (!automatic && server.getGameTime() < readyAt) return AmmoPressMenu.ManualState.COOLDOWN;
        if (!fits(result)) return AmmoPressMenu.ManualState.OUTPUT_FULL;
        if (!hasMaterials()) return AmmoPressMenu.ManualState.BLOCKED;
        if (automatic) return AmmoPressMenu.ManualState.AUTOMATIC;
        return isRedstoneControlled(server) ? AmmoPressMenu.ManualState.REDSTONE : AmmoPressMenu.ManualState.READY;
    }

    boolean tryPressManually() {
        return tryPress(true);
    }

    private boolean isRedstoneControlled(ServerLevel level) {
        if (level.hasNeighborSignal(worldPosition)) return true;
        for (var side : Direction.values()) {
            var neighbor = level.getBlockState(worldPosition.relative(side));
            if (neighbor.getBlock() instanceof DiodeBlock) {
                if (neighbor.getValue(BlockStateProperties.HORIZONTAL_FACING) == side) return true;
            } else if (neighbor.getBlock() instanceof RedstoneWireBlock) {
                if (side == Direction.UP || (side.getAxis().isHorizontal()
                        && neighbor.getValue(RedstoneWireBlock.PROPERTY_BY_DIRECTION.get(side.getOpposite())).isConnected())) return true;
            } else if (neighbor.isSignalSource()) return true;
        }
        return false;
    }

    /** Attempts one batch on the server for manual and pulse triggers. */
    public boolean tryPress() {
        return tryPress(false);
    }

    private boolean tryPress(boolean manual) {
        if (!(level instanceof ServerLevel server) || isRemoved() || !server.isLoaded(worldPosition)) return false;
        var result = batch.result();
        var state = manualState(server, result);
        if (state != AmmoPressMenu.ManualState.READY && (manual || state != AmmoPressMenu.ManualState.REDSTONE)) return false;
        finish(server, result);
        return true;
    }

    private void finish(ServerLevel server, ItemStack result) {
        for (int slot = 0; slot < batch.inputs.size(); slot++) {
            var stack = getItem(slot);
            stack.shrink(batch.inputs.get(slot).cost(stack));
        }
        var output = getItem(OUTPUT);
        if (output.isEmpty()) items.set(OUTPUT, result);
        else output.grow(result.getCount());
        progress = 0;
        // All batches lock out external triggers. The motor pays for its own next cycle.
        readyAt = server.getGameTime() + COOLDOWN;
        setPressed(server, true);
        setChanged();
    }

    private boolean hasMaterials() {
        for (int slot = 0; slot < batch.inputs.size(); slot++) {
            var stack = getItem(slot);
            int cost = batch.inputs.get(slot).cost(stack);
            if (cost == 0 || stack.getCount() < cost) return false;
        }
        return true;
    }

    private boolean fits(ItemStack result) {
        var output = getItem(OUTPUT);
        return (output.isEmpty() || ItemStack.isSameItemSameComponents(output, result))
                && output.getCount() + result.getCount() <= getMaxStackSize(result);
    }

    int outputSignal() {
        var output = getItem(OUTPUT);
        return output.isEmpty() ? 0 : 1 + 14 * output.getCount() / getMaxStackSize(output);
    }

    @Override public boolean canPlaceItem(int slot, ItemStack stack) { return batch.accepts(slot, stack); }

    @Override public int[] getSlotsForFace(Direction side) {
        return switch (side) {
            case UP -> INPUT_SLOTS;
            case DOWN -> OUTPUT_SLOTS;
            default -> NO_SLOTS;
        };
    }

    @Override public boolean canPlaceItemThroughFace(int slot, ItemStack stack, Direction side) {
        return side == Direction.UP && canPlaceItem(slot, stack);
    }

    @Override public boolean canTakeItemThroughFace(int slot, ItemStack stack, Direction side) {
        return side == Direction.DOWN && slot == OUTPUT;
    }
}
