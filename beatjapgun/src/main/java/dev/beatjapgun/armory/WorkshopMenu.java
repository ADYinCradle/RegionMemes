package dev.beatjapgun.armory;

import dev.beatjapgun.armory.WorkshopModule.Socket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

public final class WorkshopMenu extends AbstractContainerMenu {
    public static final int ASSEMBLE = 0;
    public static final int INVENTORY_START = 1 + Socket.values().length;
    public static final int HOTBAR_START = INVENTORY_START + 27;
    private final SimpleContainer work = new SimpleContainer(1);
    private final SimpleContainer loose = new SimpleContainer(Socket.values().length);
    private final ContainerLevelAccess access;
    private final Player owner;

    public WorkshopMenu(int id, Inventory inventory) { this(id, inventory, ContainerLevelAccess.NULL); }

    public WorkshopMenu(int id, Inventory inventory, ContainerLevelAccess access) {
        super(Armory.MENU.get(), id);
        this.access = access;
        owner = inventory.player;
        addSlot(new Slot(work, 0, 20, 71) {
            @Override public boolean mayPlace(ItemStack stack) { return Armory.bodyOf(stack) != null; }
            @Override public int getMaxStackSize() { return 1; }
        });
        for (var socket : Socket.values()) {
            boolean left = socket == Socket.CHARM || socket == Socket.MAGAZINE;
            boolean upper = socket == Socket.CHARM || socket == Socket.OPTIC;
            addSlot(new FittingSlot(socket, left ? 76 : 264, upper ? 32 : 109));
        }
        addStandardInventorySlots(inventory, 72, 155);
    }

    public static int slotFor(Socket socket) { return 1 + socket.ordinal(); }
    public ItemStack workpiece() { return work.getItem(0); }
    public WeaponBody body() { return Armory.bodyOf(workpiece()); }
    public WorkshopModule fitting(Socket socket) { return Armory.moduleOf(getSlot(slotFor(socket)).getItem()); }

    // On a blank these are real, uncommitted items. On an existing gun its saved loadout owns them.
    private final class FittingSlot extends Slot {
        private final Socket socket;
        FittingSlot(Socket socket, int x, int y) {
            super(loose, socket.ordinal(), x, y);
            this.socket = socket;
        }

        @Override public int getMaxStackSize() { return 1; }
        @Override public boolean isActive() {
            var body = body();
            return body != null && body.sockets.contains(socket);
        }
        @Override public boolean mayPickup(Player player) { return isActive(); }
        @Override public boolean mayPlace(ItemStack stack) {
            var module = Armory.moduleOf(stack);
            return isActive() && module != null && module.socket == socket;
        }
        @Override public ItemStack getItem() {
            if (!(workpiece().getItem() instanceof HistoricGun)) return super.getItem();
            var module = GunLoadout.of(workpiece()).installed(socket);
            return module == null ? ItemStack.EMPTY : new ItemStack(Armory.module(module));
        }
        @Override public ItemStack remove(int count) {
            if (!(workpiece().getItem() instanceof HistoricGun)) return super.remove(count);
            var previous = getItem();
            if (count <= 0 || previous.isEmpty()) return ItemStack.EMPTY;
            set(ItemStack.EMPTY);
            return previous;
        }
        @Override public void set(ItemStack stack) {
            if (!stack.isEmpty() && !mayPlace(stack)) return;
            var target = workpiece();
            if (!(target.getItem() instanceof HistoricGun gun)) {
                super.set(stack);
                return;
            }
            var previous = GunLoadout.of(target);
            var next = Armory.moduleOf(stack);
            if (previous.installed(socket) == next) return;
            var changed = previous.changeModule(target, gun.body, socket, next);
            int refund = previous.rounds() - changed.rounds();
            if (refund > 0 && owner.level() instanceof ServerLevel)
                WorkshopInventory.give(owner, new ItemStack(Armory.AMMO.get(), refund));
            work.setChanged();
        }
    }

    @Override public boolean stillValid(Player player) { return stillValid(access, player, Armory.WORKSHOP.get()); }

    @Override public void clicked(int index, int button, ContainerInput input, Player player) {
        if (!stillValid(player) || index >= slots.size() || (index >= 0 && !getSlot(index).isActive())) return;
        var old = workpiece().getItem();
        super.clicked(index, button, input, player);
        if (!workpiece().is(old)) returnLoose(player);
    }

    private void returnLoose(Player player) {
        if (loose.isEmpty()) return;
        if (player.level() instanceof ServerLevel) clearContainer(player, loose);
        else loose.clearContent();
    }

    @Override public void removed(Player player) {
        super.removed(player);
        if (player.level() instanceof ServerLevel) {
            clearContainer(player, work);
            returnLoose(player);
        }
    }

    @Override public ItemStack quickMoveStack(Player player, int index) {
        if (index < 0 || index >= slots.size() || !stillValid(player)) return ItemStack.EMPTY;
        var slot = getSlot(index);
        var stack = slot.getItem();
        if (stack.isEmpty() || !slot.mayPickup(player)) return ItemStack.EMPTY;
        var original = stack.copy();
        boolean moved;
        if (index < INVENTORY_START) {
            moved = moveItemStackTo(stack, INVENTORY_START, slots.size(), true);
        } else if (Armory.bodyOf(stack) != null) {
            if (!workpiece().isEmpty()) return ItemStack.EMPTY;
            moved = moveItemStackTo(stack, 0, 1, false);
        } else {
            var module = Armory.moduleOf(stack);
            if (module != null) {
                int target = slotFor(module.socket);
                if (!getSlot(target).mayPlace(stack) || getSlot(target).hasItem()) return ItemStack.EMPTY;
                moved = moveItemStackTo(stack, target, target + 1, false);
            } else if (index < HOTBAR_START) {
                moved = moveItemStackTo(stack, HOTBAR_START, slots.size(), false);
            } else {
                moved = moveItemStackTo(stack, INVENTORY_START, HOTBAR_START, false);
            }
        }
        if (!moved) return ItemStack.EMPTY;
        if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
        else slot.setChanged();
        slot.onTake(player, stack);
        if (index == 0) returnLoose(player);
        return original;
    }

    @Override public boolean clickMenuButton(Player player, int button) {
        var body = body();
        if (button != ASSEMBLE || !(player.level() instanceof ServerLevel) || !stillValid(player)
                || body == null || !getCarried().isEmpty()) return false;
        var source = work.removeItemNoUpdate(0);
        var result = source;
        if (!(source.getItem() instanceof HistoricGun)) {
            result = new ItemStack(Armory.gun(body));
            for (var socket : body.sockets) {
                var module = Armory.moduleOf(loose.removeItemNoUpdate(socket.ordinal()));
                if (module != null) GunLoadout.of(result).changeModule(result, body, socket, module);
            }
        }
        setCarried(result);
        broadcastChanges();
        return true;
    }
}
