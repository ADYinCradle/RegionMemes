package dev.regionalmemes.dumpling;

import com.mojang.serialization.MapCodec;
import dev.regionalmemes.RegionalMemes;
import java.util.List;
import net.minecraft.core.NonNullList;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.CustomRecipe;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.level.Level;

public final class TableDumplingRecipe extends CustomRecipe {
    private static final int NO_FILLING = -1;
    private static final TableDumplingRecipe INSTANCE = new TableDumplingRecipe();

    public static final RecipeSerializer<TableDumplingRecipe> SERIALIZER = new RecipeSerializer<>(
            MapCodec.unit(INSTANCE), StreamCodec.unit(INSTANCE));

    private TableDumplingRecipe() {
    }

    @Override
    public boolean matches(CraftingInput input, Level level) {
        return findFillingSlot(input) != NO_FILLING;
    }

    @Override
    public ItemStack assemble(CraftingInput input) {
        int fillingSlot = findFillingSlot(input);
        if (fillingSlot == NO_FILLING) {
            return ItemStack.EMPTY;
        }

        ItemStack filling = input.getItem(fillingSlot).copyWithCount(1);
        ItemStack result = RegionalMemes.TABLE_DUMPLING_ITEM.toStack();
        result.set(DataComponents.CONTAINER, ItemContainerContents.fromItems(List.of(filling)));
        return result;
    }

    @Override
    public NonNullList<ItemStack> getRemainingItems(CraftingInput input) {
        NonNullList<ItemStack> remaining = super.getRemainingItems(input);
        int fillingSlot = findFillingSlot(input);
        if (fillingSlot != NO_FILLING) {
            // The filling stays inside the dumpling and can return its container when eaten.
            remaining.set(fillingSlot, ItemStack.EMPTY);
        }
        return remaining;
    }

    @Override
    public RecipeSerializer<TableDumplingRecipe> getSerializer() {
        return RegionalMemes.TABLE_DUMPLING_RECIPE.get();
    }

    private static int findFillingSlot(CraftingInput input) {
        if (input.ingredientCount() != 4) {
            return NO_FILLING;
        }

        int wheatSlots = 0;
        int fillingSlot = NO_FILLING;
        int edibleWheatSlot = NO_FILLING;
        for (int slot = 0; slot < input.size(); slot++) {
            ItemStack stack = input.getItem(slot);
            if (stack.is(Items.WHEAT)) {
                wheatSlots++;
                if (edibleWheatSlot == NO_FILLING && stack.has(DataComponents.FOOD)) {
                    edibleWheatSlot = slot;
                }
            } else if (!stack.isEmpty() && stack.has(DataComponents.FOOD)) {
                fillingSlot = slot;
            }
        }

        if (wheatSlots == 3) {
            return fillingSlot;
        }
        if (wheatSlots == 4) {
            return edibleWheatSlot;
        }
        return NO_FILLING;
    }
}
