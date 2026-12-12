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
                            int duration, boolean packInSeasoning, ItemStackTemplate result) implements Recipe<CookingRecipe.Input> {
    private static final MapCodec<CookingRecipe> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            StringRepresentable.fromEnum(Technique::values).fieldOf("technique").forGetter(CookingRecipe::technique),
            Ingredient.CODEC.fieldOf("ingredient").forGetter(CookingRecipe::ingredient),
            Codec.intRange(1, 64).optionalFieldOf("ingredient_count", 1).forGetter(CookingRecipe::count),
            Ingredient.CODEC.optionalFieldOf("seasoning").forGetter(CookingRecipe::seasoning),
            Codec.intRange(1, 32000).optionalFieldOf("duration", 40).forGetter(CookingRecipe::duration),
            Codec.BOOL.optionalFieldOf("pack_in_seasoning", false).forGetter(CookingRecipe::packInSeasoning),
            ItemStackTemplate.CODEC.fieldOf("result").forGetter(CookingRecipe::result)
    ).apply(instance, CookingRecipe::new));
    static final RecipeSerializer<CookingRecipe> SERIALIZER = serializer(CODEC);
    // The original barrel serializer remains readable for existing data packs.
    static final RecipeSerializer<CookingRecipe> LEGACY_BREWING = serializer(RecordCodecBuilder.mapCodec(instance -> instance.group(
            Ingredient.CODEC.fieldOf("ingredient").forGetter(CookingRecipe::ingredient),
            ItemStackTemplate.CODEC.fieldOf("result").forGetter(CookingRecipe::result)
    ).apply(instance, (input, result) -> new CookingRecipe(Technique.FERMENT, input, 1, Optional.empty(), 200, false, result))));

    private static RecipeSerializer<CookingRecipe> serializer(MapCodec<CookingRecipe> codec) {
        return new RecipeSerializer<>(codec, ByteBufCodecs.fromCodecWithRegistries(codec.codec()));
    }

    public enum Technique implements StringRepresentable {
        MIX("mix", "base", "extra", "sauce"), PLATE("dip", "ingredient", "pairing", "dish"),
        DRY("dry", "ingredient", "extra", "dish"), FRY("fry", "ingredient", "oil", "dish"),
        FERMENT("ferment", "base", "extra", "product"),
        WRAP("wrap", "dough", "filling", "dish"), GRIND("grind", "ingredient", "extra", "product"),
        WASH("wash", "ingredient", "extra", "product"), SOAK("soak", "ingredient", "extra", "product"),
        BOIL("boil", "ingredient", "water", "product"), BRAISE("braise", "ingredient", "pairing", "dish"),
        PRESS("press", "ingredient", "bottle", "product"), SMOKE("smoke", "ingredient", "extra", "product"),
        CURE("cure", "ingredient", "salt", "product"), KNEAD("knead", "base", "water", "product"),
        ROLL("roll", "dough", "extra", "product"), SHAPE("shape", "ingredient", "extra", "product"), ACETIFY("acetify", "base", "extra", "product");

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
                case WRAP, KNEAD, ROLL, SHAPE -> PLATE;
                case SOAK -> WASH;
                case BRAISE -> BOIL;
                case SMOKE -> DRY;
                case CURE, ACETIFY -> FERMENT;
                case GRIND -> MIX;
                default -> this;
            };
        }

        boolean timedByEnvironment() { return this == FRY || this == BOIL || this == BRAISE || this == SMOKE || this == ACETIFY; }
        boolean usesBath() { return this == WASH || this == SOAK; }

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

    int primaryUsed(Input input) {
        return batches(input) * count;
    }

    private int batches(Input input) {
        return technique.usesBath() ? Math.min(4, input.ingredient.getCount() / count) : 1;
    }

    @Override
    public ItemStack assemble(Input input) {
        var dish = result.create();
        dish.setCount(dish.getCount() * batches(input));
        if (technique == Technique.WRAP) {
            dish.set(DataComponents.CONTAINER, ItemContainerContents.fromItems(List.of(input.seasoning.copyWithCount(1))));
        } else if (technique == Technique.PLATE && input.seasoning.has(DataComponents.POTION_CONTENTS)) {
            dish.set(DataComponents.POTION_CONTENTS, input.seasoning.get(DataComponents.POTION_CONTENTS));
        } else if (technique == Technique.BOIL) {
            forCooking(dish, input.ingredient);
        }
        return dish;
    }

    private static void forCooking(ItemStack dish, ItemStack ingredient) {
        if (ingredient.has(DataComponents.CONTAINER)) dish.set(DataComponents.CONTAINER, ingredient.get(DataComponents.CONTAINER));
        if (ingredient.has(DataComponents.POTION_CONTENTS)) dish.set(DataComponents.POTION_CONTENTS, ingredient.get(DataComponents.POTION_CONTENTS));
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
