package dev.regionalmemes.guangdong;

import dev.regionalmemes.RegionalMemes;
import java.util.Optional;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.ItemStackTemplate;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.RecipeBookCategories;
import net.minecraft.world.item.crafting.RecipeBookCategory;
import net.minecraft.world.item.crafting.RecipePropertySet;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SingleItemRecipe;
import net.neoforged.neoforge.event.RegisterRecipePropertiesEvent;

public final class BarrelBrewingRecipe extends SingleItemRecipe {
    public static final RecipeSerializer<BarrelBrewingRecipe> SERIALIZER = new RecipeSerializer<>(
            simpleMapCodec(BarrelBrewingRecipe::new), simpleStreamCodec(BarrelBrewingRecipe::new));
    static final ResourceKey<RecipePropertySet> INPUTS = ResourceKey.create(RecipePropertySet.TYPE_KEY,
            Identifier.fromNamespaceAndPath(RegionalMemes.MOD_ID, "barrel_brewing_input"));

    private BarrelBrewingRecipe(CommonInfo info, Ingredient ingredient, ItemStackTemplate result) {
        super(info, ingredient, result);
    }

    public static void registerInputs(RegisterRecipePropertiesEvent event) {
        event.register(INPUTS, recipe -> recipe instanceof BarrelBrewingRecipe brewing
                ? Optional.of(brewing.input()) : Optional.empty());
    }

    @Override
    public RecipeType<BarrelBrewingRecipe> getType() {
        return RegionalMemes.BARREL_BREWING.get();
    }

    @Override
    public RecipeSerializer<BarrelBrewingRecipe> getSerializer() {
        return SERIALIZER;
    }

    @Override
    public String group() {
        return "";
    }

    @Override
    public RecipeBookCategory recipeBookCategory() {
        return RecipeBookCategories.CRAFTING_MISC;
    }
}
