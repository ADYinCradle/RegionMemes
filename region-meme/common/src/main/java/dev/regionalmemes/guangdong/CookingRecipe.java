package dev.regionalmemes.guangdong;

import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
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

public record CookingRecipe(Technique technique, Ingredient ingredient, Ingredient seasoning, ItemStackTemplate result)
        implements Recipe<CookingRecipe.Input> {
    private static final MapCodec<CookingRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            StringRepresentable.fromEnum(Technique::values).fieldOf("technique").forGetter(CookingRecipe::technique),
            Ingredient.CODEC.fieldOf("ingredient").forGetter(CookingRecipe::ingredient),
            Ingredient.CODEC.fieldOf("seasoning").forGetter(CookingRecipe::seasoning),
            ItemStackTemplate.CODEC.fieldOf("result").forGetter(CookingRecipe::result)
    ).apply(instance, CookingRecipe::new));
    static final RecipeSerializer<CookingRecipe> SERIALIZER = new RecipeSerializer<>(CODEC,
            ByteBufCodecs.fromCodecWithRegistries(CODEC.codec()));
    static final ResourceKey<RecipePropertySet> INGREDIENTS = inputKey("cooking_ingredients");
    static final ResourceKey<RecipePropertySet> SEASONINGS = inputKey("cooking_seasonings");

    public enum Technique implements StringRepresentable {
        MIX("mix"), DIP("dip");

        private final String name;

        Technique(String name) {
            this.name = name;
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

    private static ResourceKey<RecipePropertySet> inputKey(String name) {
        return ResourceKey.create(RecipePropertySet.TYPE_KEY, GuangdongCooking.id(name));
    }

    static void registerInputs(RegisterRecipePropertiesEvent event) {
        event.register(INGREDIENTS, recipe -> recipe instanceof CookingRecipe dish ? Optional.of(dish.ingredient) : Optional.empty());
        event.register(SEASONINGS, recipe -> recipe instanceof CookingRecipe dish ? Optional.of(dish.seasoning) : Optional.empty());
    }

    @Override
    public boolean matches(Input input, Level level) {
        return technique == input.technique && ingredient.test(input.ingredient) && seasoning.test(input.seasoning);
    }

    @Override
    public ItemStack assemble(Input input) {
        return result.create();
    }

    @Override
    public RecipeSerializer<CookingRecipe> getSerializer() {
        return SERIALIZER;
    }

    @Override
    public RecipeType<CookingRecipe> getType() {
        return GuangdongCooking.COOKING.get();
    }

    @Override
    public PlacementInfo placementInfo() {
        return PlacementInfo.create(List.of(ingredient, seasoning));
    }

    @Override
    public RecipeBookCategory recipeBookCategory() {
        return RecipeBookCategories.CRAFTING_MISC;
    }

    @Override
    public boolean showNotification() {
        return false;
    }

    @Override
    public String group() {
        return "";
    }
}
