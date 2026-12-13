package dev.regionalmemes.cooking;

import dev.regionalmemes.RegionalMemes;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.consume_effects.ConsumeEffect;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class Kitchen {
    private static final String MOD_ID = RegionalMemes.MOD_ID;
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES = DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, MOD_ID);
    private static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, MOD_ID);
    private static final DeferredRegister<RecipeType<?>> RECIPES = DeferredRegister.create(Registries.RECIPE_TYPE, MOD_ID);
    private static final DeferredRegister<RecipeSerializer<?>> SERIALIZERS = DeferredRegister.create(Registries.RECIPE_SERIALIZER, MOD_ID);
    private static final DeferredRegister<ConsumeEffect.Type<?>> EFFECTS = DeferredRegister.create(Registries.CONSUME_EFFECT_TYPE, MOD_ID);

    // Keep the original block and item ID in existing kitchens.
    public static final DeferredBlock<Block> COUNTER = BLOCKS.registerBlock("cooking_table",
            ServingCounterBlock::new, properties -> properties.strength(2.5F).sound(SoundType.WOOD).noOcclusion());
    public static final DeferredBlock<KitchenUtensilBlock> BOWL = BLOCKS.registerBlock("seasoning_bowl",
            properties -> new KitchenUtensilBlock(properties, CookingRecipe.Technique.MIX, KitchenUtensilBlock.BOWL),
            properties -> properties.strength(0.8F).sound(SoundType.DECORATED_POT).noOcclusion());
    public static final DeferredBlock<KitchenUtensilBlock> BOARD = BLOCKS.registerBlock("cutting_board",
            properties -> new KitchenUtensilBlock(properties, CookingRecipe.Technique.PLATE, KitchenUtensilBlock.BOARD),
            properties -> properties.strength(1.5F).sound(SoundType.WOOD).noOcclusion());
    public static final DeferredBlock<KitchenUtensilBlock> WOK = BLOCKS.registerBlock("wok",
            properties -> new KitchenUtensilBlock(properties, CookingRecipe.Technique.FRY, KitchenUtensilBlock.WOK),
            properties -> properties.strength(2.0F).sound(SoundType.METAL).noOcclusion());
    public static final DeferredBlock<KitchenUtensilBlock> BASKET = BLOCKS.registerBlock("draining_basket",
            properties -> new KitchenUtensilBlock(properties, CookingRecipe.Technique.WASH, Block.box(1, 0, 1, 15, 7, 15)),
            properties -> properties.strength(1).sound(SoundType.BAMBOO_WOOD).noOcclusion());
    public static final DeferredBlock<KitchenUtensilBlock> POT = BLOCKS.registerBlock("stockpot",
            properties -> new KitchenUtensilBlock(properties, CookingRecipe.Technique.BOIL, Block.box(1, 0, 1, 15, 11, 15)),
            properties -> properties.strength(2).sound(SoundType.METAL).noOcclusion());
    public static final DeferredBlock<KitchenUtensilBlock> PRESS = BLOCKS.registerBlock("hand_press",
            properties -> new KitchenUtensilBlock(properties, CookingRecipe.Technique.PRESS, Block.box(1, 0, 2, 15, 14, 14)),
            properties -> properties.strength(2).sound(SoundType.WOOD).noOcclusion());
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<KitchenUtensilEntity>> UTENSIL =
            BLOCK_ENTITIES.register("kitchen_utensil", () -> new BlockEntityType<>(KitchenUtensilEntity::new, BOWL.get(), BOARD.get(), WOK.get(), BASKET.get(), POT.get(), PRESS.get()));
    public static final DeferredHolder<MenuType<?>, MenuType<CookingMenu>> MENU = MENUS.register("cooking_table",
            () -> IMenuTypeExtension.create(CookingMenu::new));
    public static final DeferredHolder<RecipeType<?>, RecipeType<CookingRecipe>> COOKING =
            RECIPES.register("cooking", RecipeType::simple);
    static final DeferredHolder<ConsumeEffect.Type<?>, ConsumeEffect.Type<DishBonus>> DISH_BONUS =
            EFFECTS.register("dish_bonus", () -> DishBonus.TYPE);

    public static void register(IEventBus bus) {
        ITEMS.registerSimpleBlockItem(COUNTER);
        ITEMS.registerSimpleBlockItem(BOWL);
        ITEMS.registerSimpleBlockItem(BOARD);
        ITEMS.registerSimpleBlockItem(WOK);
        ITEMS.registerSimpleBlockItem(BASKET);
        ITEMS.registerSimpleBlockItem(POT);
        ITEMS.registerSimpleBlockItem(PRESS);
        FoodSources.register(bus);
        BLOCKS.register(bus);
        BLOCK_ENTITIES.register(bus);
        ITEMS.register(bus);
        MENUS.register(bus);
        RECIPES.register(bus);
        SERIALIZERS.register("cooking", () -> CookingRecipe.SERIALIZER);
        SERIALIZERS.register("barrel_brewing", () -> CookingRecipe.LEGACY_BREWING);
        SERIALIZERS.register(bus);
        EFFECTS.register(bus);
        bus.addListener(CookingRecipe::registerInputs);
        NeoForge.EVENT_BUS.addListener(DishBonus::onPlayerClone);
    }

    static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(MOD_ID, path);
    }
}
