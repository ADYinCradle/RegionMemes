package dev.beatjapgun.industry;

import dev.beatjapgun.power.io.menu.MachineIOMenu;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;

public final class AmmoPressMenu extends MachineIOMenu {
    enum ManualState { BLOCKED, READY, AUTOMATIC, OUTPUT_FULL, REDSTONE, COOLDOWN, DAMAGED, NO_POWER }
    private static final ManualState[] STATES = ManualState.values();
    public static final int PRESS = AmmoPressBatch.VALUES.length;
    private static final int INVENTORY_START = AmmoPressBlockEntity.OUTPUT + 1;
    private static final int HOTBAR_START = INVENTORY_START + 27;
    private static final int SELECTION = 0, MANUAL = 1, PROGRESS = 2, ENERGY_LOW = 3, ENERGY_HIGH = 4, DATA_COUNT = 5;
    private final @Nullable AmmoPressBlockEntity press;
    private final ContainerData data;

    public AmmoPressMenu(int id, Inventory inventory) {
        this(id, inventory, new SimpleContainer(INVENTORY_START), null);
    }

    AmmoPressMenu(int id, Inventory inventory, AmmoPressBlockEntity press) {
        this(id, inventory, press, press);
    }

    private AmmoPressMenu(int id, Inventory inventory, Container container, @Nullable AmmoPressBlockEntity press) {
        super(AmmoPressBlock.MENU.get(), id, press);
        this.press = press;
        addSlot(new PressSlot(container, AmmoPressBlockEntity.CASES, 21, 43));
        addSlot(new PressSlot(container, AmmoPressBlockEntity.POWDER, 21, 62));
        addSlot(new PressSlot(container, AmmoPressBlockEntity.METAL, 21, 81));
        addSlot(new PressSlot(container, AmmoPressBlockEntity.OUTPUT, 141, 47));
        addStandardInventorySlots(inventory, 8, 120);
        data = press == null ? new SimpleContainerData(DATA_COUNT) : new ContainerData() {
            @Override public int get(int index) {
                return switch (index) {
                    case SELECTION -> press.batch().ordinal();
                    case MANUAL -> press.manualState().ordinal();
                    case PROGRESS -> press.progress();
                    case ENERGY_LOW -> press.energyStorage().getAmountAsInt() & 0x7fff;
                    case ENERGY_HIGH -> press.energyStorage().getAmountAsInt() >>> 15;
                    default -> throw new IndexOutOfBoundsException(index);
                };
            }
            @Override public void set(int index, int value) {}
            @Override public int getCount() { return DATA_COUNT; }
        };
        addDataSlots(data);
        addFaceData();
    }

    private final class PressSlot extends Slot {
        PressSlot(Container container, int slot, int x, int y) { super(container, slot, x, y); }

        @Override public boolean mayPlace(ItemStack stack) { return batch().accepts(getContainerSlot(), stack); }
    }

    public int selection() { return data.get(SELECTION); }
    AmmoPressBatch batch() { return AmmoPressBatch.VALUES[selection()]; }
    ManualState manualState() { return STATES[data.get(MANUAL)]; }
    public int progress() { return data.get(PROGRESS); }
    public int energy() { return data.get(ENERGY_HIGH) << 15 | data.get(ENERGY_LOW); }
    public boolean damaged() { return manualState() == ManualState.DAMAGED; }

    @Override public boolean stillValid(Player player) { return press == null || press.stillValid(player); }

    @Override public boolean clickMenuButton(Player player, int button) {
        if (button < 0) return super.clickMenuButton(player, button);
        if (press == null || button > PRESS || !stillValid(player) || !press.canOpen(player)) return false;
        if (button == PRESS) return press.tryPressManually();
        return press.select(AmmoPressBatch.VALUES[button]);
    }

    private boolean moveToPress(ItemStack stack) {
        // Vanilla can merge into an occupied slot without asking mayPlace after a batch switch.
        for (int i = 0; i < AmmoPressBlockEntity.OUTPUT; i++) {
            if (getSlot(i).mayPlace(stack)) return moveItemStackTo(stack, i, i + 1, false);
        }
        return false;
    }

    @Override public ItemStack quickMoveStack(Player player, int index) {
        if (index < 0 || index >= slots.size() || !stillValid(player)) return ItemStack.EMPTY;
        var slot = getSlot(index);
        var stack = slot.getItem();
        if (stack.isEmpty()) return ItemStack.EMPTY;
        var original = stack.copy();
        if (index < INVENTORY_START) {
            if (!moveItemStackTo(stack, INVENTORY_START, slots.size(), true)) return ItemStack.EMPTY;
        } else if (!moveToPress(stack)) {
            int start = index < HOTBAR_START ? HOTBAR_START : INVENTORY_START;
            int end = index < HOTBAR_START ? slots.size() : HOTBAR_START;
            if (!moveItemStackTo(stack, start, end, false)) return ItemStack.EMPTY;
        }
        if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
        else slot.setChanged();
        slot.onTake(player, stack);
        return original;
    }
}
