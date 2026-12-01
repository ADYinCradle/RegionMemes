package dev.regionalmemes.guangdong;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.component.DataComponents;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.resources.ResourceKey;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemStackTemplate;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraft.world.item.crafting.PlacementInfo;
import net.minecraft.world.item.crafting.Recipe;
import net.minecraft.world.item.crafting.RecipeBookCategories;
import net.minecraft.world.item.crafting.RecipeBookCategory;
import net.minecraft.world.item.crafting.RecipeInput;
import net.minecraft.world.item.crafting.RecipePropertySet;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;
import net.neoforged.neoforge.event.RegisterRecipePropertiesEvent;

public record CookingRecipe(Technique technique, Ingredient ingredient, Optional<Ingredient> seasoning,
                           int duration, ItemStackTemplate result) implements Recipe<CookingRecipe.Input> {
    private static final MapCodec<CookingRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            StringRepresentable.fromEnum(Technique::values).fieldOf("technique").forGetter(CookingRecipe::technique),
            Ingredient.CODEC.fieldOf("ingredient").forGetter(CookingRecipe::ingredient),
            Ingredient.CODEC.optionalFieldOf("seasoning").forGetter(CookingRecipe::seasoning),
            Codec.intRange(1, 32000).optionalFieldOf("duration", 40).forGetter(CookingRecipe::duration),
            ItemStackTemplate.CODEC.fieldOf("result").forGetter(CookingRecipe::result)
    ).apply(instance, CookingRecipe::new));
    static final RecipeSerializer<CookingRecipe> SERIALIZER = new RecipeSerializer<>(CODEC,
            ByteBufCodecs.fromCodecWithRegistries(CODEC.codec()));

    public enum Technique implements StringRepresentable {
        MIX("mix"), PLATE("dip");

        private final String name;
        final ResourceKey<RecipePropertySet> ingredients;
        final ResourceKey<RecipePropertySet> seasonings;

        Technique(String name) {
            this.name = name;
            ingredients = ResourceKey.create(RecipePropertySet.TYPE_KEY, GuangdongCooking.id(name + "_ingredients"));
            seasonings = ResourceKey.create(RecipePropertySet.TYPE_KEY, GuangdongCooking.id(name + "_seasonings"));
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }

    public record Input(Technique technique, ItemStack ingredient, ItemStack seasoning) implements RecipeInput {
        @Override
        public ItemStack getItem(int index) {
            return switch (index) {
                case 0 -> ingredient;
                case 1 -> seasoning;
                default -> throw new IndexOutOfBoundsException(index);
            };
        }

        @Override
        public int size() {
            return 2;
        }
    }

    static void registerInputs(RegisterRecipePropertiesEvent event) {
        for (var method : Technique.values()) {
            event.register(method.ingredients, recipe -> recipe instanceof CookingRecipe r && r.technique == method
                    ? Optional.of(r.ingredient) : Optional.empty());
            event.register(method.seasonings, recipe -> recipe instanceof CookingRecipe r && r.technique == method
                    ? r.seasoning : Optional.empty());
        }
    }

    @Override
    public boolean matches(Input input, Level level) {
        return technique == input.technique && ingredient.test(input.ingredient)
                && Ingredient.testOptionalIngredient(seasoning, input.seasoning);
    }

    @Override
    public ItemStack assemble(Input input) {
        var dish = result.create();
        if (technique == Technique.PLATE && input.seasoning.has(DataComponents.POTION_CONTENTS)) {
            dish.set(DataComponents.POTION_CONTENTS, input.seasoning.get(DataComponents.POTION_CONTENTS));
        }
        return dish;
    }

    @Override
    public RecipeSerializer<CookingRecipe> getSerializer() { return SERIALIZER; }

    @Override
    public RecipeType<CookingRecipe> getType() { return GuangdongCooking.COOKING.get(); }

    @Override
    public PlacementInfo placementInfo() {
        return PlacementInfo.create(seasoning.map(extra -> List.of(ingredient, extra)).orElseGet(() -> List.of(ingredient)));
    }

    @Override
    public RecipeBookCategory recipeBookCategory() { return RecipeBookCategories.CRAFTING_MISC; }

    @Override
    public boolean showNotification() { return false; }

    @Override
    public String group() { return ""; }
}
