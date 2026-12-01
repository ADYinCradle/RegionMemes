package dev.regionalmemes.cooking;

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
import net.minecraft.world.item.component.ItemContainerContents;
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

public record CookingRecipe(Technique technique, Ingredient ingredient, int count, Optional<Ingredient> seasoning,
                            int duration, ItemStackTemplate result) implements Recipe<CookingRecipe.Input> {
    private static final MapCodec<CookingRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            StringRepresentable.fromEnum(Technique::values).fieldOf("technique").forGetter(CookingRecipe::technique),
            Ingredient.CODEC.fieldOf("ingredient").forGetter(CookingRecipe::ingredient),
            Codec.intRange(1, 64).optionalFieldOf("ingredient_count", 1).forGetter(CookingRecipe::count),
            Ingredient.CODEC.optionalFieldOf("seasoning").forGetter(CookingRecipe::seasoning),
            Codec.intRange(1, 32000).optionalFieldOf("duration", 40).forGetter(CookingRecipe::duration),
            ItemStackTemplate.CODEC.fieldOf("result").forGetter(CookingRecipe::result)
    ).apply(instance, CookingRecipe::new));
    static final RecipeSerializer<CookingRecipe> SERIALIZER = serializer(CODEC);
    // The original barrel serializer remains readable for existing data packs.
    static final RecipeSerializer<CookingRecipe> LEGACY_BREWING = serializer(RecordCodecBuilder.mapCodec(instance -> instance.group(
            Ingredient.CODEC.fieldOf("ingredient").forGetter(CookingRecipe::ingredient),
            ItemStackTemplate.CODEC.fieldOf("result").forGetter(CookingRecipe::result)
    ).apply(instance, (input, result) -> new CookingRecipe(Technique.FERMENT, input, 1, Optional.empty(), 200, result))));

    private static RecipeSerializer<CookingRecipe> serializer(MapCodec<CookingRecipe> codec) {
        return new RecipeSerializer<>(codec, ByteBufCodecs.fromCodecWithRegistries(codec.codec()));
    }

    public enum Technique implements StringRepresentable {
        MIX("mix", "base", "extra", "sauce"), PLATE("dip", "ingredient", "pairing", "dish"),
        DRY("dry", "ingredient", "extra", "dish"), FRY("fry", "ingredient", "oil", "dish"),
        FERMENT("ferment", "base", "extra", "product"),
        WRAP("wrap", "dough", "filling", "dish"), GRIND("grind", "base", "bottle", "product");

        private final String name;
        public final String primaryLabel, secondaryLabel, resultLabel;
        final ResourceKey<RecipePropertySet> ingredients, seasonings;

        Technique(String name, String primary, String secondary, String result) {
            this.name = name;
            primaryLabel = primary;
            secondaryLabel = secondary;
            resultLabel = result;
            ingredients = ResourceKey.create(RecipePropertySet.TYPE_KEY, Kitchen.id(name + "_ingredients"));
            seasonings = ResourceKey.create(RecipePropertySet.TYPE_KEY, Kitchen.id(name + "_seasonings"));
        }

        public Technique station() {
            return switch (this) {
                case WRAP -> PLATE;
                case GRIND -> MIX;
                default -> this;
            };
        }

        @Override
        public String getSerializedName() { return name; }
    }

    public record Input(Technique station, ItemStack ingredient, ItemStack seasoning) implements RecipeInput {
        @Override
        public ItemStack getItem(int index) {
            return switch (index) {
                case 0 -> ingredient;
                case 1 -> seasoning;
                default -> throw new IndexOutOfBoundsException(index);
            };
        }
        @Override
        public int size() { return 2; }
    }

    static void registerInputs(RegisterRecipePropertiesEvent event) {
        for (var station : Technique.values()) {
            if (station.station() != station) {
                event.register(station.ingredients, recipe -> recipe instanceof CookingRecipe r && r.technique == station
                        ? Optional.of(r.ingredient) : Optional.empty());
                continue;
            }
            event.register(station.ingredients, recipe -> recipe instanceof CookingRecipe r && r.technique.station() == station
                    ? Optional.of(r.ingredient) : Optional.empty());
            event.register(station.seasonings, recipe -> recipe instanceof CookingRecipe r && r.technique.station() == station
                    ? r.seasoning : Optional.empty());
        }
    }

    static Technique suggestTechnique(Technique station, ItemStack ingredient, Level level) {
        if (!ingredient.isEmpty()) {
            for (var method : Technique.values()) {
                if (method != station && method.station() == station && level.recipeAccess().propertySet(method.ingredients).test(ingredient)) {
                    return method;
                }
            }
        }
        return station;
    }

    @Override
    public boolean matches(Input input, Level level) {
        if (technique.station() != input.station || !ingredient.test(input.ingredient) || input.ingredient.getCount() < count) return false;
        if (technique == Technique.WRAP) {
            return input.seasoning.has(DataComponents.FOOD) && seasoning.map(i -> i.test(input.seasoning)).orElse(true);
        }
        return Ingredient.testOptionalIngredient(seasoning, input.seasoning);
    }

    @Override
    public ItemStack assemble(Input input) {
        var dish = result.create();
        if (technique == Technique.WRAP) {
            dish.set(DataComponents.CONTAINER, ItemContainerContents.fromItems(List.of(input.seasoning.copyWithCount(1))));
        } else if (technique == Technique.PLATE && input.seasoning.has(DataComponents.POTION_CONTENTS)) {
            dish.set(DataComponents.POTION_CONTENTS, input.seasoning.get(DataComponents.POTION_CONTENTS));
        }
        return dish;
    }

    @Override
    public RecipeSerializer<CookingRecipe> getSerializer() { return SERIALIZER; }
    @Override
    public RecipeType<CookingRecipe> getType() { return Kitchen.COOKING.get(); }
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
