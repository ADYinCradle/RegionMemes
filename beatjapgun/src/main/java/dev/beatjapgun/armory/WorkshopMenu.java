package dev.beatjapgun.armory;

import dev.beatjapgun.industry.FittingItems;
import dev.beatjapgun.industry.MaterialTier;
import java.util.ArrayList;
import java.util.List;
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
    public static final int MAX_SLOTS = 4;
    public static final int INVENTORY_START = 1 + MAX_SLOTS;
    public static final int HOTBAR_START = INVENTORY_START + 27;
    private final SimpleContainer work = new SimpleContainer(1);
    private final SimpleContainer loose = new SimpleContainer(MAX_SLOTS);
    private final ContainerLevelAccess access;
    private final Player owner;

    public WorkshopMenu(int id, Inventory inventory) { this(id, inventory, ContainerLevelAccess.NULL); }

    public WorkshopMenu(int id, Inventory inventory, ContainerLevelAccess access) {
        super(Armory.MENU.get(), id);
        this.access = access;
        owner = inventory.player;
        addSlot(new Slot(work, 0, 31, 42) {
            @Override public boolean mayPlace(ItemStack stack) { return Armory.bodyOf(stack) != null; }
            @Override public int getMaxStackSize() { return 1; }
        });
        for (int i = 0; i < MAX_SLOTS; i++) {
            addSlot(new FittingSlot(i, 19 + 24 * (i % 2), 82 + 24 * (i / 2)));
        }
        addStandardInventorySlots(inventory, 72, 155);
    }

    public static int slotFor(int index) { return 1 + index; }
    public ItemStack workpiece() { return work.getItem(0); }
    public WeaponBody body() { return Armory.bodyOf(workpiece()); }
    public WorkshopModule fitting(int index) { return Armory.moduleOf(getSlot(slotFor(index)).getItem()); }
    public List<GunLoadout.Fitting> fittings() {
        var result = new ArrayList<GunLoadout.Fitting>();
        var body = body();
        if (body != null) for (int i = 0; i < body.slotCount; i++) {
            var stack = getSlot(slotFor(i)).getItem();
            var part = Armory.moduleOf(stack);
            if (part != null) result.add(new GunLoadout.Fitting(i, part, MaterialTier.of(stack)));
        }
        return result;
    }

    // On a blank these are real, uncommitted items. On an existing gun its saved loadout owns them.
    private final class FittingSlot extends Slot {
        private final int position;
        FittingSlot(int position, int x, int y) {
            super(loose, position, x, y);
            this.position = position;
        }

        @Override public int getMaxStackSize() { return 1; }
        @Override public boolean isActive() {
            var body = body();
            return body != null && position < body.slotCount;
        }
        @Override public boolean mayPickup(Player player) { return isActive(); }
        @Override public boolean mayPlace(ItemStack stack) {
            var module = Armory.moduleOf(stack);
            return isActive() && module != null;
        }
        @Override public ItemStack getItem() {
            if (!(workpiece().getItem() instanceof HistoricGun)) return super.getItem();
            var fitting = GunLoadout.of(workpiece()).fittingAt(position);
            if (fitting == null) return ItemStack.EMPTY;
            var stack = new ItemStack(Armory.module(fitting.part()));
            FittingItems.setTier(stack, fitting.tier());
            return stack;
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
            if (!isActive()) return;
            var previous = GunLoadout.of(target);
            var installed = previous.fittingAt(position);
            var next = Armory.moduleOf(stack);
            var tier = MaterialTier.of(stack);
            if (installed == null ? next == null : installed.part() == next && installed.tier() == tier) return;
            var changed = previous.changeModule(target, gun.body, position, next, tier);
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
                var body = body();
                if (body == null) return ItemStack.EMPTY;
                moved = moveItemStackTo(stack, slotFor(0), slotFor(body.slotCount), false);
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
            for (int i = 0; i < body.slotCount; i++) {
                var stack = loose.removeItemNoUpdate(i);
                var module = Armory.moduleOf(stack);
                if (module != null) GunLoadout.of(result).changeModule(result, body, i, module, MaterialTier.of(stack));
            }
        }
        setCarried(result);
        broadcastChanges();
        return true;
    }
}
