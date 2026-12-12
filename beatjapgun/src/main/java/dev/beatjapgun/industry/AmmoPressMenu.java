package dev.beatjapgun.industry;

import dev.beatjapgun.industry.AmmoPressBlockEntity.Caliber;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;

public final class AmmoPressMenu extends AbstractContainerMenu {
    enum ManualState { BLOCKED, READY, AUTOMATIC, AUTO_BLOCKED, REDSTONE, COOLDOWN, DAMAGED }
    private static final ManualState[] STATES = ManualState.values();
    public static final int PRESS = Caliber.VALUES.length;
    private static final int INVENTORY_START = AmmoPressBlockEntity.OUTPUT + 1;
    private static final int HOTBAR_START = INVENTORY_START + 27;
    private static final int SELECTION = 0, MANUAL = 1, PROGRESS = 2, ENERGY = 3, DATA_COUNT = 4;
    private final @Nullable AmmoPressBlockEntity press;
    private final ContainerData data;

    public AmmoPressMenu(int id, Inventory inventory) {
        this(id, inventory, new SimpleContainer(INVENTORY_START), null);
    }

    AmmoPressMenu(int id, Inventory inventory, AmmoPressBlockEntity press) {
        this(id, inventory, press, press);
    }

    private AmmoPressMenu(int id, Inventory inventory, Container container, @Nullable AmmoPressBlockEntity press) {
        super(AmmoPressBlock.MENU.get(), id);
        this.press = press;
        addSlot(new PressSlot(container, AmmoPressBlockEntity.CASES, 17, 18));
        addSlot(new PressSlot(container, AmmoPressBlockEntity.POWDER, 17, 37));
        addSlot(new PressSlot(container, AmmoPressBlockEntity.METAL, 17, 56));
        addSlot(new PressSlot(container, AmmoPressBlockEntity.OUTPUT, 145, 25));
        addStandardInventorySlots(inventory, 8, 84);
        data = press == null ? new SimpleContainerData(DATA_COUNT) : new ContainerData() {
            @Override public int get(int index) {
                return switch (index) {
                    case SELECTION -> press.caliber().ordinal();
                    case MANUAL -> press.manualState().ordinal();
                    case PROGRESS -> press.progress();
                    case ENERGY -> press.energyStorage().getAmountAsInt();
                    default -> throw new IndexOutOfBoundsException(index);
                };
            }
            @Override public void set(int index, int value) {}
            @Override public int getCount() { return DATA_COUNT; }
        };
        addDataSlots(data);
    }

    private static final class PressSlot extends Slot {
        PressSlot(Container container, int slot, int x, int y) { super(container, slot, x, y); }

        @Override public boolean mayPlace(ItemStack stack) { return AmmoPressBlockEntity.accepts(getContainerSlot(), stack); }
    }

    public int selection() { return data.get(SELECTION); }
    ManualState manualState() { return STATES[data.get(MANUAL)]; }
    public int progress() { return data.get(PROGRESS); }
    public int energy() { return data.get(ENERGY); }
    public boolean damaged() { return manualState() == ManualState.DAMAGED; }

    @Override public boolean stillValid(Player player) { return press == null || press.stillValid(player); }

    @Override public boolean clickMenuButton(Player player, int button) {
        if (press == null || !stillValid(player)) return false;
        if (button == PRESS) return press.tryPressManually();
        if (button < 0 || button >= Caliber.VALUES.length) return false;
        return press.select(Caliber.VALUES[button]);
    }

    @Override public ItemStack quickMoveStack(Player player, int index) {
        if (index < 0 || index >= slots.size() || !stillValid(player)) return ItemStack.EMPTY;
        var slot = getSlot(index);
        var stack = slot.getItem();
        if (stack.isEmpty()) return ItemStack.EMPTY;
        var original = stack.copy();
        if (index < INVENTORY_START) {
            if (!moveItemStackTo(stack, INVENTORY_START, slots.size(), true)) return ItemStack.EMPTY;
        } else if (!moveItemStackTo(stack, 0, AmmoPressBlockEntity.OUTPUT, false)) {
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
