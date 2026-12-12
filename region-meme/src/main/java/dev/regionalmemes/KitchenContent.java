package dev.regionalmemes;

import dev.regionalmemes.cooking.BrewingBarrelBlock;
import dev.regionalmemes.cooking.BrewingBarrelBlockEntity;
import dev.regionalmemes.cooking.DishBonus;
import dev.regionalmemes.cooking.FoodSources;
import dev.regionalmemes.cooking.Kitchen;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.Consumables;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.item.consume_effects.PlaySoundConsumeEffect;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.level.BlockDropsEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

final class KitchenContent {
    private static final String MOD_ID = RegionalMemes.MOD_ID;
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MOD_ID);
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, MOD_ID);
    private static final DeferredRegister<CreativeModeTab> TABS =
            DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MOD_ID);
    private static final TagKey<Item> KITCHENWARE = tabItems("kitchenware");
    private static final TagKey<Item> INGREDIENTS = tabItems("ingredients");
    private static final TagKey<Item> FUNCTIONAL_BLOCKS = tabItems("functional_blocks");

    static final DeferredItem<Item> DIPPING_SAUCE = ITEMS.registerSimpleItem("dipping_sauce");
    static final DeferredItem<Item> SAN_ZHI = ITEMS.registerSimpleItem("san_zhi", properties -> properties
            .food(new FoodProperties.Builder().nutrition(6).saturationModifier(0.6F).alwaysEdible().build(),
                    Consumables.defaultFood().onConsume(new DishBonus(Attributes.MAX_HEALTH, 2))
                            .onConsume(new PlaySoundConsumeEffect(BuiltInRegistries.SOUND_EVENT.wrapAsHolder(SoundEvents.BAT_AMBIENT))).build())
            .component(DataComponents.LORE, new ItemLore(List.of(Component.translatable("tooltip.regional_memes.san_zhi")))));
    static final DeferredItem<Item> FRIED_CICADA = ITEMS.registerSimpleItem("fried_cicada",
            properties -> properties.food(new FoodProperties.Builder().nutrition(5).saturationModifier(0.6F).build()));
    static final DeferredItem<Item> SOYBEAN_PASTE = ITEMS.registerSimpleItem("soybean_paste",
            properties -> properties.food(new FoodProperties.Builder().nutrition(2).saturationModifier(0.3F).build()));
    static final DeferredItem<Item> SEED_OIL = ITEMS.registerSimpleItem("seed_oil",
            properties -> properties.stacksTo(16).craftRemainder(Items.GLASS_BOTTLE));
    static final DeferredItem<Item> RAT = ITEMS.registerSimpleItem("rat", properties -> properties
            .component(DataComponents.LORE, new ItemLore(List.of(Component.translatable("tooltip.regional_memes.rat")))));
    static final DeferredItem<Item> SOYBEAN = ITEMS.registerItem("soybean",
            properties -> new BlockItem(FoodSources.SOY_CROP.get(), properties.useItemDescriptionPrefix()));
    static final DeferredItem<Item> SOY_SAUCE = ITEMS.registerSimpleItem("soy_sauce", p -> p.craftRemainder(Items.GLASS_BOTTLE));
    static final DeferredItem<Item> VINEGAR = ITEMS.registerSimpleItem("vinegar", p -> p.craftRemainder(Items.GLASS_BOTTLE));
    static final DeferredBlock<BrewingBarrelBlock> BREWING_BARREL = BLOCKS.registerBlock("brewing_barrel",
            BrewingBarrelBlock::new, properties -> properties.strength(2.5F).sound(SoundType.WOOD));
    static final DeferredItem<BlockItem> BREWING_BARREL_ITEM = ITEMS.registerSimpleBlockItem(BREWING_BARREL);
    static final DeferredHolder<BlockEntityType<?>, BlockEntityType<BrewingBarrelBlockEntity>>
            BREWING_BARREL_ENTITY = BLOCK_ENTITIES.register("brewing_barrel",
                    () -> new BlockEntityType<>(BrewingBarrelBlockEntity::new, BREWING_BARREL.get()));
    private KitchenContent() {}

    static void register(IEventBus bus) {
        RegionalDishes.register(bus);
        Kitchen.register(bus);
        BLOCKS.register(bus);
        ITEMS.register(bus);
        BLOCK_ENTITIES.register(bus);
        TABS.register("kitchenware", () -> CreativeModeTab.builder()
                .title(Component.translatable("itemGroup.regional_memes.kitchenware"))
                .icon(RegionalMemes.DRYING_RACK_ITEM::toStack)
                .displayItems((parameters, output) -> parameters.holders().lookupOrThrow(Registries.ITEM)
                        .get(KITCHENWARE).ifPresent(items -> items.forEach(item -> output.accept(item.value()))))
                .build());
        TABS.register(bus);
        bus.addListener(KitchenContent::addToCreativeTab);
        NeoForge.EVENT_BUS.addListener(KitchenContent::showRawFilling);
    }

    private static TagKey<Item> tabItems(String name) {
        return TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath(MOD_ID, "creative_tabs/" + name));
    }

    private static void addToCreativeTab(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey().equals(CreativeModeTabs.INGREDIENTS)) {
            addTaggedItems(event, INGREDIENTS);
        }
        if (event.getTabKey().equals(CreativeModeTabs.FOOD_AND_DRINKS)) {
            event.accept(SAN_ZHI);
            event.accept(FRIED_CICADA);
            event.accept(SOYBEAN_PASTE);
        }
        if (event.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) {
            addTaggedItems(event, FUNCTIONAL_BLOCKS);
        }
    }

    // The base mod already adds its cicada and drying rack to the vanilla tabs.
    private static void addTaggedItems(BuildCreativeModeTabContentsEvent event, TagKey<Item> contents) {
        event.getParameters().holders().lookupOrThrow(Registries.ITEM).get(contents)
                .ifPresent(items -> items.forEach(holder -> {
                    if (holder.value() != RegionalMemes.CICADA_NYMPH.get()
                            && holder.value() != RegionalMemes.DRYING_RACK_ITEM.get()) {
                        event.accept(holder.value());
                    }
                }));
    }

    private static void showRawFilling(ItemTooltipEvent event) {
        var stack = event.getItemStack();
        if (stack.is(BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath(MOD_ID, "raw_dumpling")))) {
            RegionalMemes.appendFilling(event, stack);
        }
    }

    static void addEggDrop(BlockDropsEvent event, ServerPlayer player, ServerLevel level, BlockPos pos) {
        if (player.getMainHandItem().is(Items.SHEARS) && !event.getState().getValue(LeavesBlock.PERSISTENT)
                && level.getRandom().nextInt(8) == 0) {
            var twig = BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath(MOD_ID, "cicada_egg_twig"));
            var eggs = new ItemEntity(level, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, new ItemStack(twig));
            eggs.setDefaultPickUpDelay();
            event.getDrops().add(eggs);
        }
    }
}
