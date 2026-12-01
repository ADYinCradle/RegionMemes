package dev.beatjapgun.industry;

import dev.beatjapgun.armory.Armory;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.NonNullList;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.ContainerHelper;
import net.minecraft.world.WorldlyContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.DiodeBlock;
import net.minecraft.world.level.block.RedstoneWireBlock;
import net.minecraft.world.level.block.entity.BaseContainerBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.neoforged.neoforge.common.Tags;

public final class AmmoPressBlockEntity extends BaseContainerBlockEntity implements WorldlyContainer {
    public static final int CASES = 0, POWDER = 1, METAL = 2, OUTPUT = 3;
    static final int CASE_COST = 16, POWDER_COST = 3;
    private static final int COOLDOWN = 20;
    private static final TagKey<Item> LEAD_INGOTS = TagKey.create(Registries.ITEM,
            Identifier.fromNamespaceAndPath("c", "ingots/lead"));
    private static final int[] INPUT_SLOTS = {CASES, POWDER, METAL}, OUTPUT_SLOTS = {OUTPUT}, NO_SLOTS = {};

    enum Caliber {
        MAUSER_792("ammo_792x57_mauser", "7.92×57", 16),
        ARISAKA("ammo_65x50_arisaka", "6.5×50", 16),
        MAUSER_763("ammo_763_mauser", "7.63", 32),
        NAMBU("ammo_8x22_nambu", "8×22", 32),
        ACP("ammo_45_acp", ".45 ACP", 32);

        static final Caliber[] VALUES = values();
        final ResourceKey<Item> ammo;
        final String label;
        final int rounds;

        Caliber(String id, String label, int rounds) {
            ammo = ResourceKey.create(Registries.ITEM, Armory.id(id));
            this.label = label;
            this.rounds = rounds;
        }

        ItemStack batch() { return new ItemStack(BuiltInRegistries.ITEM.getValueOrThrow(ammo), rounds); }

        static Caliber fromSave(String id) {
            for (var caliber : VALUES) if (caliber.ammo.identifier().getPath().equals(id)) return caliber;
            return MAUSER_792;
        }
    }

    private NonNullList<ItemStack> items = NonNullList.withSize(OUTPUT + 1, ItemStack.EMPTY);
    private Caliber caliber = Caliber.MAUSER_792;
    private long readyAt;
    private boolean powered;
    private boolean checkPowerOnTick = true;

    AmmoPressBlockEntity(BlockPos pos, BlockState state) { super(AmmoPressBlock.BLOCK_ENTITY.get(), pos, state); }

    @Override public int getContainerSize() { return OUTPUT + 1; }
    @Override protected NonNullList<ItemStack> getItems() { return items; }
    @Override protected void setItems(NonNullList<ItemStack> items) { this.items = items; }
    @Override protected Component getDefaultName() { return Component.translatable("block.beatjapgun.ammo_press"); }
    @Override protected AmmoPressMenu createMenu(int id, Inventory inventory) { return new AmmoPressMenu(id, inventory, this); }

    @Override protected void loadAdditional(ValueInput input) {
        super.loadAdditional(input);
        items.clear();
        ContainerHelper.loadAllItems(input, items);
        caliber = Caliber.fromSave(input.getStringOr("caliber", ""));
        readyAt = input.getLongOr("ready_at", 0);
        powered = input.getBooleanOr("powered", false);
        checkPowerOnTick = true;
    }

    @Override protected void saveAdditional(ValueOutput output) {
        super.saveAdditional(output);
        ContainerHelper.saveAllItems(output, items);
        output.putString("caliber", caliber.ammo.identifier().getPath());
        output.putLong("ready_at", readyAt);
        output.putBoolean("powered", powered);
    }

    @Override public void onLoad() { checkPowerOnTick = true; }

    static void tick(Level level, BlockPos pos, BlockState state, AmmoPressBlockEntity press) {
        if (!(level instanceof ServerLevel server)) return;
        if (press.checkPowerOnTick) {
            press.checkPowerOnTick = false;
            press.updatePower(server);
        }
        if (state.getValue(AmmoPressBlock.PRESSED) && level.getGameTime() >= press.readyAt) {
            press.setPressed(server, false);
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

    void select(Caliber selected) {
        if (caliber != selected) {
            caliber = selected;
            setChanged();
        }
    }

    boolean canPressManually() {
        return level instanceof ServerLevel server && server.getGameTime() >= readyAt
                && canPress(caliber.batch()) && !isRedstoneControlled(server);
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

    /** Attempts one batch on the server for automation, including arsenal workers. */
    public boolean tryPress() {
        if (!(level instanceof ServerLevel server) || isRemoved() || !server.isLoaded(worldPosition)
                || server.getGameTime() < readyAt) return false;
        var batch = caliber.batch();
        if (!canPress(batch)) return false;

        var metal = getItem(METAL);
        getItem(CASES).shrink(CASE_COST);
        getItem(POWDER).shrink(POWDER_COST);
        metal.shrink(metalCost(metal));
        var output = getItem(OUTPUT);
        if (output.isEmpty()) items.set(OUTPUT, batch);
        else output.grow(batch.getCount());
        readyAt = server.getGameTime() + COOLDOWN;
        setPressed(server, true);
        setChanged();
        return true;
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
