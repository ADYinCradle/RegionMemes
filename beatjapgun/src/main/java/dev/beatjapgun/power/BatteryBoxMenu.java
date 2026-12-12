package dev.beatjapgun.power;

import net.minecraft.world.Container;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;

public final class BatteryBoxMenu extends AbstractContainerMenu {
    private static final int LOW = 0, HIGH = 1, REDSTONE = 2, DAMAGED = 3, DATA_COUNT = 4;
    private final @Nullable BatteryBoxBlockEntity battery;
    private final ContainerData data;

    BatteryBoxMenu(int id, Inventory inventory) { this(id, inventory, null); }

    BatteryBoxMenu(int id, Inventory inventory, @Nullable BatteryBoxBlockEntity battery) {
        super(BatteryBoxBlock.MENU.get(), id);
        this.battery = battery;
        addStandardInventorySlots(inventory, 8, 120);
        data = battery == null ? new SimpleContainerData(DATA_COUNT) : new ContainerData() {
            @Override public int get(int index) {
                // Keep both parts nonnegative on the signed short menu channel.
                return switch (index) {
                    case LOW -> battery.energyStorage().getAmountAsInt() & 0x7fff;
                    case HIGH -> battery.energyStorage().getAmountAsInt() >>> 15;
                    case REDSTONE -> battery.getLevel().hasNeighborSignal(battery.getBlockPos()) ? 1 : 0;
                    case DAMAGED -> battery.isDamaged() ? 1 : 0;
                    default -> throw new IndexOutOfBoundsException(index);
                };
            }

            @Override public void set(int index, int value) {}
            @Override public int getCount() { return DATA_COUNT; }
        };
        addDataSlots(data);
    }

    public int energy() { return data.get(HIGH) << 15 | data.get(LOW); }
    public boolean redstoneLocked() { return data.get(REDSTONE) != 0; }
    public boolean damaged() { return data.get(DAMAGED) != 0; }

    @Override public boolean stillValid(Player player) {
        return battery == null || Container.stillValidBlockEntity(battery, player);
    }

    @Override public void clicked(int slot, int button, ContainerInput input, Player player) {}
    @Override public ItemStack quickMoveStack(Player player, int index) { return ItemStack.EMPTY; }
}
