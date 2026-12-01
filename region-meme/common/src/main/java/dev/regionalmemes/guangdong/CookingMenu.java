package dev.regionalmemes.guangdong;

import dev.regionalmemes.guangdong.CookingRecipe.Technique;
import java.util.List;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Prediction;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AbstractContainerMenu;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.inventory.DataSlot;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeManager;
import net.minecraft.world.item.crafting.RecipePropertySet;
import net.minecraft.world.level.Level;

public final class CookingMenu extends AbstractContainerMenu {
    public static final int RESULT_SLOT = 2;
    private static final int INVENTORY_START = RESULT_SLOT + 1;
    private static final int HOTBAR_START = INVENTORY_START + 27;
    private final SimpleContainer table = new SimpleContainer(INVENTORY_START) {
        @Override
        public void setChanged() {
            super.setChanged();
            updateTechniques();
        }
    };
    private final DataSlot available = DataSlot.standalone();
    private final ContainerLevelAccess access;
    private final Level level;
    private RecipeManager lastRecipes;

    public CookingMenu(int id, Inventory inventory) {
        this(id, inventory, ContainerLevelAccess.NULL);
    }

    public CookingMenu(int id, Inventory inventory, ContainerLevelAccess access) {
        super(GuangdongCooking.MENU.get(), id);
        this.access = access;
        this.level = inventory.player.level();
        addInput(0, 24, CookingRecipe.INGREDIENTS);
        addInput(1, 77, CookingRecipe.SEASONINGS);
        addSlot(new Slot(table, RESULT_SLOT, 136, 34) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return false;
            }
        });
        addStandardInventorySlots(inventory, 8, 84);
        addDataSlot(available);
    }

    private void addInput(int index, int x, ResourceKey<RecipePropertySet> accepted) {
        addSlot(new Slot(table, index, x, 34) {
            @Override
            public boolean mayPlace(ItemStack stack) {
                return level.recipeAccess().propertySet(accepted).test(stack);
            }
        });
    }

    public boolean canCook(Technique technique) {
        return (available.get() & (1 << technique.ordinal())) != 0;
    }

    private CookingRecipe.Input input(Technique technique) {
        return new CookingRecipe.Input(technique, table.getItem(0), table.getItem(1));
    }

    private boolean fits(ItemStack result) {
        var current = table.getItem(RESULT_SLOT);
        return !result.isEmpty() && result.getItem().isEnabled(level.enabledFeatures()) && (current.isEmpty()
                || (ItemStack.isSameItemSameComponents(current, result)
                && current.getCount() + result.getCount() <= current.getMaxStackSize()));
    }

    private void updateTechniques() {
        if (!(level instanceof ServerLevel server)) {
            return;
        }
        lastRecipes = server.recipeAccess();
        int mask = 0;
        if (!table.getItem(0).isEmpty() && !table.getItem(1).isEmpty()) {
            for (Technique technique : Technique.values()) {
                var input = input(technique);
                var recipe = lastRecipes.getRecipeFor(GuangdongCooking.COOKING.get(), input, server);
                if (recipe.isPresent() && fits(recipe.get().value().assemble(input))) {
                    mask |= 1 << technique.ordinal();
                }
            }
        }
        available.set(mask);
    }

    @Override
    public void broadcastChanges() {
        if (level instanceof ServerLevel server && lastRecipes != server.recipeAccess()) {
            updateTechniques();
        }
        super.broadcastChanges();
    }

    @Override
    public boolean clickMenuButton(Player player, int button) {
        var techniques = Technique.values();
        if (!(level instanceof ServerLevel server) || !stillValid(player) || button < 0 || button >= techniques.length) {
            return false;
        }
        var input = input(techniques[button]);
        var recipe = server.recipeAccess().getRecipeFor(GuangdongCooking.COOKING.get(), input, server);
        if (recipe.isEmpty()) {
            return false;
        }
        var result = recipe.get().value().assemble(input);
        if (!fits(result)) {
            return false;
        }
        player.triggerRecipeCrafted(recipe.get(), List.of(input.ingredient(), input.seasoning()));
        for (int slot = 0; slot < RESULT_SLOT; slot++) {
            var remainder = table.removeItem(slot, 1).getCraftingRemainder();
            if (remainder != null) {
                player.getInventory().placeItemBackInInventory(remainder.create(), Prediction.SERVER_ONLY);
            }
        }
        result.grow(table.getItem(RESULT_SLOT).getCount());
        table.setItem(RESULT_SLOT, result);
        access.execute((world, pos) -> world.playSound(null, pos, SoundEvents.BOTTLE_EMPTY, SoundSource.BLOCKS, 0.5F, 1.2F));
        broadcastChanges();
        return true;
    }

    @Override
    public ItemStack quickMoveStack(Player player, int index) {
        Slot slot = getSlot(index);
        ItemStack stack = slot.getItem();
        if (stack.isEmpty()) {
            return ItemStack.EMPTY;
        }
        ItemStack before = stack.copy();
        boolean moved;
        if (index < INVENTORY_START) {
            moved = moveItemStackTo(stack, INVENTORY_START, slots.size(), true);
        } else if (getSlot(0).mayPlace(stack) || getSlot(1).mayPlace(stack)) {
            moved = moveItemStackTo(stack, 0, RESULT_SLOT, false);
        } else if (index < HOTBAR_START) {
            moved = moveItemStackTo(stack, HOTBAR_START, slots.size(), false);
        } else {
            moved = moveItemStackTo(stack, INVENTORY_START, HOTBAR_START, false);
        }
        if (!moved) {
            return ItemStack.EMPTY;
        }
        if (stack.isEmpty()) {
            slot.setByPlayer(ItemStack.EMPTY);
        } else {
            slot.setChanged();
        }
        slot.onTake(player, stack);
        return before;
    }

    @Override
    public boolean stillValid(Player player) {
        return stillValid(access, player, GuangdongCooking.TABLE.get());
    }

    @Override
    public void removed(Player player) {
        super.removed(player);
        if (level instanceof ServerLevel) {
            clearContainer(player, table);
        }
    }
}
