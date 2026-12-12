package dev.beatjapgun.industry;

import dev.beatjapgun.armory.Armory;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.DiodeBlock;
import net.minecraft.world.level.block.RedstoneWireBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.neoforged.neoforge.common.Tags;

public final class AmmoPressBlockEntity extends PoweredContainerBlockEntity {
    public static final int CASES = 0, POWDER = 1, METAL = 2, OUTPUT = 3;
    static final int CASE_COST = 16, POWDER_COST = 3;
    private static final int COOLDOWN = 20;
    static final int FE_PER_TICK = 30, AUTO_TICKS = 10;
    private static final int CAPACITY = 2 * AUTO_TICKS * FE_PER_TICK;
    private static final TagKey<Item> LEAD_INGOTS = TagKey.create(Registries.ITEM,
            Identifier.fromNamespaceAndPath("c", "ingots/lead"));
    private static final int[] INPUT_SLOTS = {CASES, POWDER, METAL}, OUTPUT_SLOTS = {OUTPUT}, NO_SLOTS = {};

    enum Caliber {
        RIFLE("rifle_ammo", 16),
        PISTOL("pistol_ammo", 32);

        static final Caliber[] VALUES = values();
        final ResourceKey<Item> ammo;
        final int rounds;

        Caliber(String id, int rounds) {
            ammo = ResourceKey.create(Registries.ITEM, Armory.id(id));
            this.rounds = rounds;
        }

        ItemStack batch() { return new ItemStack(BuiltInRegistries.ITEM.getValueOrThrow(ammo), rounds); }

        static Caliber fromSave(String id) {
            return switch (id) {
                case "pistol_ammo", "pistol_round", "ammo_763_mauser", "ammo_8x22_nambu", "ammo_45_acp",
                        "7.63", "8mm", "8 mm", ".45" -> PISTOL;
                default -> RIFLE;
            };
        }
    }

    private Caliber caliber = Caliber.RIFLE;
    private int progress;
    private long readyAt;
    private boolean powered;
    private boolean checkPowerOnTick = true;

    AmmoPressBlockEntity(BlockPos pos, BlockState state) {
        super(AmmoPressBlock.BLOCK_ENTITY.get(), pos, state, OUTPUT + 1, CAPACITY, FE_PER_TICK);
    }

    @Override protected AmmoPressMenu createMenu(int id, Inventory inventory) { return new AmmoPressMenu(id, inventory, this); }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        caliber = Caliber.fromSave(input.getStringOr("caliber", ""));
        progress = Math.clamp(input.getIntOr("progress", 0), 0, AUTO_TICKS - 1);
        readyAt = input.getLongOr("ready_at", 0);
        powered = input.getBooleanOr("powered", false);
        checkPowerOnTick = true;
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        output.putString("caliber", caliber.ammo.identifier().getPath());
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
        if (hasMotorPower()) {
            var batch = caliber.batch();
            if (canPress(batch)) {
                consumeEnergy(FE_PER_TICK);
                if (++progress == AUTO_TICKS) {
                    finish(level, batch);
                    return;
                }
            }
        }
        if (state.getValue(AmmoPressBlock.PRESSED) && (level.getGameTime() >= readyAt || progress == AUTO_TICKS / 2)) {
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

    Caliber caliber() { return caliber; }
    int progress() { return progress; }
    boolean hasMotorPower() { return energyStorage().getAmountAsInt() >= FE_PER_TICK; }

    boolean select(Caliber selected) {
        if (isDamaged()) return false;
        if (caliber != selected) {
            caliber = selected;
            progress = 0;
            setChanged();
        }
        return true;
    }

    private boolean canTrigger(ServerLevel server) {
        return !isDamaged() && !hasMotorPower() && server.getGameTime() >= readyAt;
    }

    AmmoPressMenu.ManualState manualState() {
        var server = (ServerLevel) level;
        if (isDamaged()) return AmmoPressMenu.ManualState.DAMAGED;
        if (hasMotorPower()) return canPress(caliber.batch()) ? AmmoPressMenu.ManualState.AUTOMATIC
                : AmmoPressMenu.ManualState.AUTO_BLOCKED;
        if (server.getGameTime() < readyAt) return AmmoPressMenu.ManualState.COOLDOWN;
        if (!canPress(caliber.batch())) return AmmoPressMenu.ManualState.BLOCKED;
        return isRedstoneControlled(server) ? AmmoPressMenu.ManualState.REDSTONE : AmmoPressMenu.ManualState.READY;
    }

    boolean tryPressManually() {
        return level instanceof ServerLevel server && !isRedstoneControlled(server) && tryPress();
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
        if (!(level instanceof ServerLevel server) || isRemoved() || !server.isLoaded(worldPosition)
                || !canTrigger(server)) return false;
        var batch = caliber.batch();
        if (!canPress(batch)) return false;
        finish(server, batch);
        return true;
    }

    private void finish(ServerLevel server, ItemStack batch) {
        var metal = getItem(METAL);
        getItem(CASES).shrink(CASE_COST);
        getItem(POWDER).shrink(POWDER_COST);
        metal.shrink(metalCost(metal));
        var output = getItem(OUTPUT);
        if (output.isEmpty()) items.set(OUTPUT, batch);
        else output.grow(batch.getCount());
        progress = 0;
        // All batches lock out external triggers. The motor pays for its own next cycle.
        readyAt = server.getGameTime() + COOLDOWN;
        setPressed(server, true);
        setChanged();
    }

    private boolean canPress(ItemStack batch) {
        var cases = getItem(CASES);
        var powder = getItem(POWDER);
        var metal = getItem(METAL);
        int metalCost = metalCost(metal);
        var output = getItem(OUTPUT);
        return cases.is(Armory.CARTRIDGE_CASE.get()) && cases.getCount() >= CASE_COST
                && powder.is(Items.GUNPOWDER) && powder.getCount() >= POWDER_COST
                && metalCost > 0 && metal.getCount() >= metalCost
                && (output.isEmpty() || ItemStack.isSameItemSameComponents(output, batch))
                && output.getCount() + batch.getCount() <= getMaxStackSize(batch);
    }

    static int metalCost(ItemStack stack) {
        if (stack.is(LEAD_INGOTS)) return 1;
        return stack.is(Tags.Items.NUGGETS_IRON) ? 2 : 0;
    }

    static boolean accepts(int slot, ItemStack stack) {
        return switch (slot) {
            case CASES -> stack.is(Armory.CARTRIDGE_CASE.get());
            case POWDER -> stack.is(Items.GUNPOWDER);
            case METAL -> metalCost(stack) > 0;
            default -> false;
        };
    }

    int outputSignal() {
        var output = getItem(OUTPUT);
        return output.isEmpty() ? 0 : 1 + 14 * output.getCount() / getMaxStackSize(output);
    }

    @Override public boolean canPlaceItem(int slot, ItemStack stack) { return accepts(slot, stack); }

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
