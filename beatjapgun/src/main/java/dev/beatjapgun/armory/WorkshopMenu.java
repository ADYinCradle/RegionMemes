package dev.beatjapgun.armory;

import java.util.Locale;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;

public final class WorkshopMenu extends AbstractContainerMenu {
    public static final int FORGE = 10, INSTALL = 20, SOCKET = 30;
    private final SimpleContainer work = new SimpleContainer(1);
    private final ContainerLevelAccess access;
    private final DataSlot feedback = DataSlot.standalone();
    enum Notice {
        NONE, NEED_BLANK, INSERT_BODY, WRONG_SOCKET, CHOOSE_MODULE, OCCUPIED, NEED_MODULE
    }

    public WorkshopMenu(int id, Inventory inventory) { this(id, inventory, ContainerLevelAccess.NULL); }

    public WorkshopMenu(int id, Inventory inventory, ContainerLevelAccess access) {
        super(Armory.MENU.get(), id);
        this.access = access;
        addDataSlot(feedback);
        addSlot(new Slot(work, 0, 154, 39) {
            @Override public boolean mayPlace(ItemStack stack) { return stack.getItem() instanceof HistoricGun; }
            @Override public int getMaxStackSize() { return 1; }
        });
        addStandardInventorySlots(inventory, 65, 132);
    }

    public ItemStack gunStack() { return work.getItem(0); }
    public Component feedback() {
        var reason = Notice.values()[feedback.get()];
        return reason == Notice.NONE ? Component.empty() :
                Component.translatable("armory.beatjapgun." + reason.name().toLowerCase(Locale.ROOT));
    }

    @Override
    public boolean stillValid(Player player) { return stillValid(access, player, Armory.WORKSHOP.get()); }

    @Override
    public void removed(Player player) {
        super.removed(player);
        if (player.level() instanceof ServerLevel) clearContainer(player, work);
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        if (index < 0 || index >= slots.size()) return ItemStack.EMPTY;
        var slot = getSlot(index);
        var stack = slot.getItem();
        if (stack.isEmpty()) return ItemStack.EMPTY;
        var original = stack.copy();
        boolean moved;
        if (index == 0) moved = moveItemStackTo(stack, 1, slots.size(), true);
        else if (stack.getItem() instanceof HistoricGun) moved = moveItemStackTo(stack, 0, 1, false);
        else if (index <= 27) moved = moveItemStackTo(stack, 28, slots.size(), false);
        else moved = moveItemStackTo(stack, 1, 28, false);
        if (!moved) return ItemStack.EMPTY;
        if (stack.isEmpty()) slot.set(ItemStack.EMPTY);
        else slot.setChanged();
        slot.onTake(player, stack);
        return original;
    }

    @Override
    public boolean clickMenuButton(Player player, int button) {
        if (!(player.level() instanceof ServerLevel) || !stillValid(player)) return false;
        if (button >= FORGE && button < FORGE + WeaponBody.values().length) {
            var body = WeaponBody.values()[button - FORGE];
            if (WorkshopInventory.take(player, Armory.blank(body), 1) == 0) return notice(Notice.NEED_BLANK);
            var result = new ItemStack(Armory.gun(body));
            if (gunStack().isEmpty()) work.setItem(0, result);
            else WorkshopInventory.give(player, result);
        } else {
            var stack = gunStack();
            if (!(stack.getItem() instanceof HistoricGun gun)) return notice(Notice.INSERT_BODY);
            var state = GunLoadout.of(stack);
            if (button >= INSTALL && button < INSTALL + WorkshopModule.values().length) {
                return install(player, gun, stack, state, WorkshopModule.values()[button - INSTALL]);
            } else if (button >= SOCKET && button < SOCKET + gun.body.sockets.size()) {
                var socket = gun.body.sockets.get(button - SOCKET);
                if (!getCarried().isEmpty()) {
                    for (var candidate : WorkshopModule.values()) {
                        if (candidate.socket == socket && getCarried().is(Armory.module(candidate)))
                            return install(player, gun, stack, state, candidate);
                    }
                    return notice(Notice.WRONG_SOCKET);
                }
                var old = state.installed(socket);
                if (old == null) return notice(Notice.CHOOSE_MODULE);
                var changed = state.changeModule(stack, gun.body, socket, null);
                WorkshopInventory.give(player, new ItemStack(Armory.module(old)));
                int overflow = state.rounds() - changed.rounds();
                if (overflow > 0) WorkshopInventory.give(player, new ItemStack(Armory.AMMO.get(), overflow));
            } else return false;
        }
        return finishChange();
    }

    private boolean install(Player player, HistoricGun gun, ItemStack stack, GunLoadout state, WorkshopModule part) {
        if (!gun.body.sockets.contains(part.socket)) return notice(Notice.WRONG_SOCKET);
        if (state.installed(part.socket) != null) return notice(Notice.OCCUPIED);
        if (getCarried().is(Armory.module(part))) {
            getCarried().consume(1, player);
            if (getCarried().isEmpty()) setCarried(ItemStack.EMPTY);
        } else if (WorkshopInventory.take(player, Armory.module(part), 1) == 0) {
            return notice(Notice.NEED_MODULE);
        }
        state.changeModule(stack, gun.body, part.socket, part);
        return finishChange();
    }

    private boolean finishChange() {
        feedback.set(Notice.NONE.ordinal());
        work.setChanged();
        broadcastChanges();
        return true;
    }

    private boolean notice(Notice reason) {
        feedback.set(reason.ordinal());
        broadcastChanges();
        return false;
    }
}
