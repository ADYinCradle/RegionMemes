package dev.regionalmemes.guangdong;

import dev.regionalmemes.RegionalMemes;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.component.Consumables;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.item.consume_effects.ConsumeEffect;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class GuangdongCooking {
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
            Block::new, properties -> properties.strength(2.5F).sound(SoundType.WOOD));
    public static final DeferredBlock<KitchenUtensilBlock> BOWL = BLOCKS.registerBlock("seasoning_bowl",
            properties -> new KitchenUtensilBlock(properties, CookingRecipe.Technique.MIX),
            properties -> properties.strength(0.8F).sound(SoundType.DECORATED_POT).noOcclusion());
    public static final DeferredBlock<KitchenUtensilBlock> BOARD = BLOCKS.registerBlock("cutting_board",
            properties -> new KitchenUtensilBlock(properties, CookingRecipe.Technique.PLATE),
            properties -> properties.strength(1.5F).sound(SoundType.WOOD).noOcclusion());
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<KitchenUtensilEntity>> UTENSIL =
            BLOCK_ENTITIES.register("kitchen_utensil", () -> new BlockEntityType<>(KitchenUtensilEntity::new, BOWL.get(), BOARD.get()));
    public static final DeferredItem<Item> SAUCE = ITEMS.registerSimpleItem("dipping_sauce");
    public static final DeferredItem<Item> SAN_ZHI = ITEMS.registerSimpleItem("san_zhi", properties -> properties
            .food(new FoodProperties.Builder().nutrition(6).saturationModifier(0.6F).alwaysEdible().build(),
                    Consumables.defaultFood().onConsume(new DishBonus(Attributes.MAX_HEALTH, 2)).build())
            .component(DataComponents.LORE, new ItemLore(List.of(Component.translatable("tooltip.regional_memes.san_zhi")))));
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
        BLOCKS.register(bus);
        BLOCK_ENTITIES.register(bus);
        ITEMS.register(bus);
        MENUS.register(bus);
        RECIPES.register(bus);
        SERIALIZERS.register("cooking", () -> CookingRecipe.SERIALIZER);
        SERIALIZERS.register(bus);
        EFFECTS.register(bus);
        bus.addListener(CookingRecipe::registerInputs);
        bus.addListener(GuangdongCooking::addToTabs);
        NeoForge.EVENT_BUS.addListener(DishBonus::onPlayerClone);
    }

    static Identifier id(String path) {
        return Identifier.fromNamespaceAndPath(MOD_ID, path);
    }

    private static void addToTabs(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey().equals(CreativeModeTabs.FOOD_AND_DRINKS)) {
            event.accept(SAN_ZHI);
        }
        if (event.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) {
            event.accept(COUNTER.get());
            event.accept(BOWL.get());
            event.accept(BOARD.get());
        }
    }
}
