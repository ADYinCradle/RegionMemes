package dev.beatjapgun.power.processor;

import dev.beatjapgun.power.PoweredMachineBlock;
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

public final class ProcessorMenu extends MachineIOMenu {
    private static final int ENERGY = 0, PROGRESS = 1, OIL = 2, DAMAGED = 3, PAUSED = 4, ACTIVE = 5, DATA_COUNT = 6;
    public final ProcessorKind kind;
    private final Container container;
    private final ContainerData data;

    ProcessorMenu(int id, Inventory inventory, RegistryFriendlyByteBuf buffer) {
        this(id, inventory, buffer.readEnum(ProcessorKind.class), null);
    }

    ProcessorMenu(int id, Inventory inventory, ProcessorBlockEntity machine) {
        this(id, inventory, machine.kind, machine);
    }

    private ProcessorMenu(int id, Inventory inventory, ProcessorKind kind, @Nullable ProcessorBlockEntity machine) {
        super(ProcessorBlock.MENU.get(), id, machine);
        this.kind = kind;
        container = machine == null ? new SimpleContainer(kind.output + 1) : machine;
        for (int slot = 0; slot < kind.output; slot++) {
            var input = kind.inputs[slot];
            addSlot(new Slot(container, slot, input.x(), input.y()) {
                @Override public boolean mayPlace(ItemStack stack) { return kind.accepts(getContainerSlot(), stack); }
            });
        }
        addSlot(new Slot(container, kind.output, kind == ProcessorKind.OIL_REFINERY ? 101 : 111, 53) {
            @Override public boolean mayPlace(ItemStack stack) { return false; }
        });
        addStandardInventorySlots(inventory, 8, 120);
        data = machine == null ? new SimpleContainerData(DATA_COUNT) : new ContainerData() {
            @Override public int get(int index) {
                return switch (index) {
                    case ENERGY -> machine.energyStorage().getAmountAsInt();
                    case PROGRESS -> machine.progress();
                    case OIL -> machine.oil();
                    case DAMAGED -> machine.isDamaged() ? 1 : 0;
                    case PAUSED -> machine.getLevel().hasNeighborSignal(machine.getBlockPos()) ? 1 : 0;
                    case ACTIVE -> machine.getBlockState().getValue(PoweredMachineBlock.ACTIVE) ? 1 : 0;
                    default -> throw new IndexOutOfBoundsException(index);
                };
            }

            @Override public void set(int index, int value) {}
            @Override public int getCount() { return DATA_COUNT; }
        };
        addDataSlots(data);
        addFaceData();
    }

    public int energy() { return data.get(ENERGY); }
    public int progress() { return data.get(PROGRESS); }
    public int oil() { return data.get(OIL); }
    public boolean damaged() { return data.get(DAMAGED) != 0; }
    public boolean paused() { return data.get(PAUSED) != 0; }
    public boolean active() { return data.get(ACTIVE) != 0; }

    @Override public boolean stillValid(Player player) { return container.stillValid(player); }

    @Override public ItemStack quickMoveStack(Player player, int index) {
        var slot = getSlot(index);
        var stack = slot.getItem();
        if (stack.isEmpty()) return ItemStack.EMPTY;
        var original = stack.copy();
        int start = kind.output + 1, hotbar = start + 27;
        if (index < start) {
            if (!moveItemStackTo(stack, start, slots.size(), true)) return ItemStack.EMPTY;
        } else if (!moveItemStackTo(stack, 0, kind.output, false)) {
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
