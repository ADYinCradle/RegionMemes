package dev.beatjapgun.power.generator;

import dev.beatjapgun.power.io.menu.MachineIOMenu;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerData;
import net.minecraft.world.inventory.SimpleContainerData;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import org.jspecify.annotations.Nullable;

public final class GeneratorMenu extends MachineIOMenu {
    private static final int ENERGY = 0, FUEL_TICKS = 1, RATE = 1, WATER = 2, GENERATED = 3, PAUSED = 4, DAMAGED = 5, DATA_COUNT = 6;
    private final @Nullable GeneratorBlockEntity machine;
    private final ContainerData data;
    public final GeneratorKind kind;

    GeneratorMenu(int id, Inventory inventory, RegistryFriendlyByteBuf buffer) {
        this(id, inventory, buffer.readEnum(GeneratorKind.class), null);
    }

    GeneratorMenu(int id, Inventory inventory, GeneratorBlockEntity machine) {
        this(id, inventory, machine.kind, machine);
    }

    private GeneratorMenu(int id, Inventory inventory, GeneratorKind kind, @Nullable GeneratorBlockEntity machine) {
        super(kind.ambient() ? GeneratorBlock.AMBIENT_MENU.get() : GeneratorBlock.FUEL_MENU.get(), id, machine);
        this.machine = machine;
        this.kind = kind;
        if (!kind.ambient()) {
            Container fuel = machine == null ? new SimpleContainer(kind.slots()) : (FuelGeneratorBlockEntity) machine;
            addSlot(new Slot(fuel, FuelGeneratorBlockEntity.FUEL, 17, 73) {
                @Override public boolean mayPlace(ItemStack stack) { return kind.accepts(stack); }
            });
            if (kind == GeneratorKind.DIESEL) {
                addSlot(new Slot(fuel, FuelGeneratorBlockEntity.EMPTY_BUCKET, 119, 73) {
                    @Override public boolean mayPlace(ItemStack stack) { return false; }
                });
            }
        }
        addStandardInventorySlots(inventory, 8, 120);
        data = machine == null ? new SimpleContainerData(DATA_COUNT) : new ContainerData() {
            @Override public int get(int index) {
                return switch (index) {
                    case ENERGY -> machine.energyStorage().getAmountAsInt();
                    case FUEL_TICKS -> machine instanceof FuelGeneratorBlockEntity fuel ? fuel.fuelTicks()
                            : ((AmbientGeneratorBlockEntity) machine).rate();
                    case WATER -> machine instanceof FuelGeneratorBlockEntity fuel ? fuel.water() : 0;
                    case GENERATED -> machine.generated();
                    case PAUSED -> machine.getLevel().hasNeighborSignal(machine.getBlockPos()) ? 1 : 0;
                    case DAMAGED -> machine.isDamaged() ? 1 : 0;
                    default -> throw new IndexOutOfBoundsException(index);
                };
            }

            @Override public void set(int index, int value) {}
            @Override public int getCount() { return DATA_COUNT; }
        };
        addDataSlots(data);
        if (!kind.ambient()) addFaceData();
    }

    public int energy() { return data.get(ENERGY); }
    public int fuelTicks() { return data.get(FUEL_TICKS); }
    public int water() { return data.get(WATER); }
    public int efficiency() { return Math.round(100F * data.get(RATE) / kind.output); }
    public int generated() { return data.get(GENERATED); }
    public boolean paused() { return data.get(PAUSED) != 0; }
    public boolean damaged() { return data.get(DAMAGED) != 0; }

    @Override public boolean stillValid(Player player) {
        return machine == null || Container.stillValidBlockEntity(machine, player);
    }

    @Override public ItemStack quickMoveStack(Player player, int index) {
        var slot = slots.get(index);
        var stack = slot.getItem();
        if (stack.isEmpty()) return ItemStack.EMPTY;
        var original = stack.copy();
        int start = kind.slots(), hotbar = start + 27;
        if (index < start) {
            if (!moveItemStackTo(stack, start, slots.size(), true)) return ItemStack.EMPTY;
        } else if (!kind.accepts(stack) || !moveItemStackTo(stack, 0, 1, false)) {
            if (index < hotbar) {
                if (!moveItemStackTo(stack, hotbar, slots.size(), false)) return ItemStack.EMPTY;
            } else if (!moveItemStackTo(stack, start, hotbar, false)) return ItemStack.EMPTY;
        }
        if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
        else slot.setChanged();
        slot.onTake(player, stack);
        return original;
    }
}
