package dev.beatjapgun.armory;

import dev.beatjapgun.industry.FittingItems;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.MaterialTier;
import dev.beatjapgun.industry.WorkshopPlating;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

public final class WorkshopMenu extends AbstractContainerMenu {
    public static final int ASSEMBLE = 0;
    public static final int PLATE = 1, STRIP_GUN = 2, STRIP_FITTING = 3;
    public static final int PREVIOUS_BLANK = 4, NEXT_BLANK = 5;
    private static final int MAKE_BLANK_START = NEXT_BLANK + 1;
    public static final int SHOW_KITS = MAKE_BLANK_START + WeaponBody.values().length, SHOW_BLANKS = SHOW_KITS + 1;
    private static final int MAKE_KIT_START = SHOW_BLANKS + 1;
    public static final int MAX_SLOTS = 4;
    public static final int PLATING_FITTING = 1 + MAX_SLOTS, PLATING_MATERIAL = PLATING_FITTING + 1;
    public static final int BARREL = PLATING_MATERIAL + 1, RECEIVER = BARREL + 1, STOCK = RECEIVER + 1;
    public static final int INVENTORY_START = STOCK + 1;
    public static final int HOTBAR_START = INVENTORY_START + 27;
    private static final List<WeaponBody> PARTS_BLANKS = List.of(WeaponBody.HANYANG_88, WeaponBody.LIAO13_RIFLE,
            WeaponBody.ZHONGZHENG_RIFLE, WeaponBody.BAYI_CARBINE, WeaponBody.C96,
            WeaponBody.BERGMANN_MP18, WeaponBody.CZECH_ZB26);
    private final SimpleContainer work = new SimpleContainer(1);
    private final SimpleContainer loose = new SimpleContainer(MAX_SLOTS);
    private final SimpleContainer plating = new SimpleContainer(2);
    private final SimpleContainer parts = new SimpleContainer(3);
    private final DataSlot blankSelection, kitPage;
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
        addSlot(new Slot(plating, 0, 239, 155) {
            @Override public boolean mayPlace(ItemStack stack) { return stack.is(Armory.FITTINGS); }
            @Override public int getMaxStackSize() { return 1; }
        });
        addSlot(new Slot(plating, 1, 275, 155) {
            @Override public boolean mayPlace(ItemStack stack) { return WorkshopPlating.isMaterial(stack); }
        });
        addSlot(new PartSlot(BARREL, Armory.GUN_BARREL.get(), 121, 66));
        addSlot(new PartSlot(RECEIVER, Armory.GUN_RECEIVER.get(), 175, 66));
        addSlot(new PartSlot(STOCK, Armory.GUN_STOCK.get(), 229, 66));
        blankSelection = addDataSlot(DataSlot.standalone());
        kitPage = addDataSlot(DataSlot.standalone());
        addStandardInventorySlots(inventory, 72, 155);
    }

    public static int slotFor(int index) { return 1 + index; }
    public ItemStack workpiece() { return work.getItem(0); }
    public WeaponBody body() { return Armory.bodyOf(workpiece()); }
    public ItemStack platingFitting() { return plating.getItem(0); }
    private boolean hasPlatingFitting() { return platingFitting().getCount() == 1 && platingFitting().is(Armory.FITTINGS); }
    public boolean canPlate() {
        return hasPlatingFitting() && WorkshopPlating.nextTier(MaterialTier.of(platingFitting()), plating.getItem(1)) != null;
    }
    public boolean canStripGun() {
        return workpiece().getItem() instanceof HistoricGun && MaterialTier.of(workpiece()) != MaterialTier.FACTORY;
    }
    public boolean canStripFitting() { return hasPlatingFitting() && MaterialTier.of(platingFitting()) != MaterialTier.FACTORY; }

    public record KitPlan(int[] costs, int[] missing, int output) {
        public boolean ready() {
            if (output < 0) return false;
            for (int count : missing) if (count > 0) return false;
            return true;
        }
    }

    public boolean showingKits() { return workpiece().isEmpty() && kitPage.get() == 1; }
    public boolean showingBlanks() { return workpiece().isEmpty() && kitPage.get() == 0; }
    public static int makeKitButton(int index) { return MAKE_KIT_START + index; }
    public KitPlan kitPlan(WorkshopEmplacement recipe) { return WorkshopInventory.plan(owner.getInventory(), recipe); }
    public WeaponBody blankBody() { return PARTS_BLANKS.get(blankSelection.get()); }
    public static int makeBlankButton(WeaponBody body) { return MAKE_BLANK_START + body.ordinal(); }
    public boolean blankNeedsStock() { return blankBody().type != WeaponBody.GunType.PISTOL; }
    public boolean blankNeedsBlueprint() {
        return blankBody() == WeaponBody.BERGMANN_MP18 || blankBody() == WeaponBody.CZECH_ZB26;
    }

    public boolean canMakeBlank() {
        var barrel = getSlot(BARREL).getItem();
        var receiver = getSlot(RECEIVER).getItem();
        var blueprint = blankNeedsBlueprint() ? blankBody().id() : null;
        return showingBlanks() && barrel.is(Armory.GUN_BARREL.get()) && receiver.is(Armory.GUN_RECEIVER.get())
                && Objects.equals(blueprint, receiver.get(Armory.BLUEPRINT_GUN.get()))
                && (!blankNeedsStock() || getSlot(STOCK).getItem().is(Armory.GUN_STOCK.get()));
    }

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

    public ItemStack previewGun() {
        var body = body();
        if (body == null) return ItemStack.EMPTY;
        var preview = workpiece().getItem() instanceof HistoricGun ? workpiece().copy() : assembleBlank(body);
        GunLoadout.syncModelData(preview);
        return preview;
    }

    private ItemStack assembleBlank(WeaponBody body) {
        var result = new ItemStack(Armory.gun(body));
        for (var fitting : fittings())
            GunLoadout.of(result).changeModule(result, body, fitting.slot(), fitting.part(), fitting.tier());
        return result;
    }

    private final class PartSlot extends Slot {
        private final Item item;

        PartSlot(int index, Item item, int x, int y) {
            super(parts, index - BARREL, x, y);
            this.item = item;
        }

        @Override public boolean isActive() { return showingBlanks(); }
        @Override public boolean mayPickup(Player player) { return isActive(); }
        @Override public boolean mayPlace(ItemStack stack) { return isActive() && stack.is(item); }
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
            return isActive() && Armory.moduleOf(stack) != null;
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
                WorkshopInventory.give(owner, new ItemStack(Armory.ammoFor(target), refund));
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
            clearContainer(player, plating);
            clearContainer(player, parts);
        }
    }

    private static int partSlot(ItemStack stack) {
        if (stack.is(Armory.GUN_BARREL.get())) return BARREL;
        if (stack.is(Armory.GUN_RECEIVER.get())) return RECEIVER;
        if (stack.is(Armory.GUN_STOCK.get())) return STOCK;
        return -1;
    }

    @Override public ItemStack quickMoveStack(Player player, int index) {
        if (index < 0 || index >= slots.size() || !stillValid(player)) return ItemStack.EMPTY;
        var slot = getSlot(index);
        var stack = slot.getItem();
        if (stack.isEmpty() || !slot.mayPickup(player)) return ItemStack.EMPTY;
        var original = stack.copy();
        int partSlot = partSlot(stack);
        boolean moved;
        if (index < INVENTORY_START) {
            moved = moveItemStackTo(stack, INVENTORY_START, slots.size(), true);
        } else if (Armory.bodyOf(stack) != null) {
            if (!workpiece().isEmpty()) return ItemStack.EMPTY;
            moved = moveItemStackTo(stack, 0, 1, false);
        } else if (Armory.moduleOf(stack) != null && body() != null) {
            moved = moveItemStackTo(stack, slotFor(0), slotFor(body().slotCount), false);
        } else if (stack.is(Armory.FITTINGS)) {
            moved = moveItemStackTo(stack, PLATING_FITTING, PLATING_FITTING + 1, false);
        } else if (WorkshopPlating.isMaterial(stack)) {
            moved = moveItemStackTo(stack, PLATING_MATERIAL, PLATING_MATERIAL + 1, false);
        } else if (partSlot >= 0 && getSlot(partSlot).mayPlace(stack)) {
            moved = moveItemStackTo(stack, partSlot, partSlot + 1, false);
        } else if (index < HOTBAR_START) {
            moved = moveItemStackTo(stack, HOTBAR_START, slots.size(), false);
        } else {
            moved = moveItemStackTo(stack, INVENTORY_START, HOTBAR_START, false);
        }
        if (!moved) return ItemStack.EMPTY;
        if (stack.isEmpty()) slot.setByPlayer(ItemStack.EMPTY);
        else slot.setChanged();
        slot.onTake(player, stack);
        if (index == 0) returnLoose(player);
        return original;
    }

    private boolean clickKitButton(Player player, int button) {
        if (player.containerMenu != this || !workpiece().isEmpty()) return false;
        if (button == SHOW_KITS || button == SHOW_BLANKS) {
            kitPage.set(button == SHOW_KITS ? 1 : 0);
            return true;
        }
        int index = button - MAKE_KIT_START;
        var recipes = WorkshopEmplacement.RECIPES;
        return kitPage.get() == 1 && index < recipes.size()
                && WorkshopInventory.makeKit(player.getInventory(), recipes.get(index));
    }

    @Override public boolean clickMenuButton(Player player, int button) {
        if (!(player.level() instanceof ServerLevel level) || !stillValid(player) || !getCarried().isEmpty()) return false;
        if (button >= SHOW_KITS) {
            if (!clickKitButton(player, button)) return false;
        } else switch (button) {
            case ASSEMBLE -> {
                var body = body();
                if (body == null) return false;
                boolean finished = workpiece().getItem() instanceof HistoricGun;
                var result = finished ? workpiece() : assembleBlank(body);
                work.removeItemNoUpdate(0);
                if (!finished) loose.clearContent();
                setCarried(result);
            }
            case PLATE -> {
                if (!hasPlatingFitting()) return false;
                var tier = WorkshopPlating.nextTier(MaterialTier.of(platingFitting()), plating.getItem(1));
                if (tier == null) return false;
                FittingItems.setTier(platingFitting(), tier);
                plating.removeItem(1, 1);
            }
            case STRIP_GUN -> {
                if (!canStripGun()) return false;
                GunTierEffects.apply(workpiece(), MaterialTier.FACTORY, level.registryAccess());
                work.setChanged();
            }
            case STRIP_FITTING -> {
                if (!canStripFitting()) return false;
                FittingItems.setTier(platingFitting(), MaterialTier.FACTORY);
                plating.setChanged();
            }
            case PREVIOUS_BLANK, NEXT_BLANK -> {
                if (!showingBlanks()) return false;
                int step = button == PREVIOUS_BLANK ? -1 : 1;
                blankSelection.set(Math.floorMod(blankSelection.get() + step, PARTS_BLANKS.size()));
            }
            default -> {
                var blank = blankBody();
                if (button != makeBlankButton(blank) || !canMakeBlank()) return false;
                var result = new ItemStack(Armory.blank(blank));
                getSlot(BARREL).remove(1);
                getSlot(RECEIVER).remove(1);
                if (blankNeedsStock()) getSlot(STOCK).remove(1);
                setCarried(result);
            }
        }
        broadcastChanges();
        return true;
    }
}
