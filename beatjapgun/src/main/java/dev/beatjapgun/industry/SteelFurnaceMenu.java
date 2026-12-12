package dev.beatjapgun.industry;

import static dev.beatjapgun.industry.SteelFurnaceBlockEntity.*;

import dev.beatjapgun.power.io.menu.MachineIOMenu;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

public final class SteelFurnaceMenu extends MachineIOMenu {
    static final int HEAT = 0, PROGRESS = 1, DAMAGED = 2, RECIPE = 3, WORKING = 4, DATA_COUNT = 5, SCALE = 1000;
    private static final int HOTBAR_START = SLOT_COUNT + 27;
    private final Container furnace;
    private final ContainerData data;

    SteelFurnaceMenu(int id, Inventory inventory) {
        this(id, inventory, new SimpleContainer(SLOT_COUNT), new SimpleContainerData(DATA_COUNT));
    }

    SteelFurnaceMenu(int id, Inventory inventory, Container furnace, ContainerData data) {
        super(SteelFurnaceBlock.MENU.get(), id, furnace instanceof SteelFurnaceBlockEntity machine ? machine : null);
        this.furnace = furnace;
        this.data = data;
        addSlot(new Slot(furnace, INPUT_LEFT, 11, 53));
        addSlot(new Slot(furnace, INPUT_RIGHT, 32, 53));
        addSlot(new Slot(furnace, FUEL, 68, 73) {
            @Override public boolean mayPlace(ItemStack stack) { return stack.has(DataComponents.COOKING_FUEL); }
        });
        addSlot(new Slot(furnace, OUTPUT, 141, 53) {
            @Override public boolean mayPlace(ItemStack stack) { return false; }
        });
        addStandardInventorySlots(inventory, 8, 120);
        addDataSlots(data);
        addFaceData();
    }

    public float heat() { return data.get(HEAT) / (float) SCALE; }
    public float progress() { return data.get(PROGRESS) / (float) SCALE; }
    public int heatPercent() { return data.get(HEAT) * 100 / SCALE; }
    public int progressPercent() { return data.get(PROGRESS) * 100 / SCALE; }
    public boolean damaged() { return data.get(DAMAGED) != 0; }
    public boolean hasRecipe() { return data.get(RECIPE) != 0; }
    public boolean working() { return data.get(WORKING) != 0; }

    @Override public boolean stillValid(Player player) { return furnace.stillValid(player); }

    @Override public ItemStack quickMoveStack(Player player, int index) {
        Slot slot = slots.get(index);
        ItemStack stack = slot.getItem();
        if (stack.isEmpty()) return ItemStack.EMPTY;
        ItemStack original = stack.copy();
        if (index < SLOT_COUNT) {
            if (!moveItemStackTo(stack, SLOT_COUNT, slots.size(), true)) return ItemStack.EMPTY;
        } else if (!moveToInput(stack, INPUT_LEFT) && !moveToInput(stack, INPUT_RIGHT)
                && !moveItemStackTo(stack, FUEL, FUEL + 1, false)) {
            if (index < HOTBAR_START) {
                if (!moveItemStackTo(stack, HOTBAR_START, slots.size(), false)) return ItemStack.EMPTY;
            } else if (!moveItemStackTo(stack, SLOT_COUNT, HOTBAR_START, false)) return ItemStack.EMPTY;
        }
        if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
        else slot.setChanged();
        slot.onTake(player, stack);
        return original;
    }

    private boolean moveToInput(ItemStack stack, int slot) {
        return furnace.canPlaceItem(slot, stack) && moveItemStackTo(stack, slot, slot + 1, false);
    }
}
