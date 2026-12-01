package dev.regionalmemes;

import com.google.gson.JsonParser;
import com.mojang.serialization.JsonOps;
import dev.regionalmemes.cooking.BrewingBarrelBlock;
import dev.regionalmemes.cooking.BrewingBarrelBlockEntity;
import dev.regionalmemes.cooking.DishBonus;
import dev.regionalmemes.cooking.Kitchen;
import dev.regionalmemes.cooking.FoodSources;
import dev.regionalmemes.drying.DryingRackBlock;
import dev.regionalmemes.drying.DryingRackBlockEntity;
import dev.regionalmemes.dumpling.TableDumplingBlock;
import dev.regionalmemes.dumpling.TableDumplingBlockEntity;
import dev.regionalmemes.dumpling.TableDumplingRecipe;
import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.consume_effects.PlaySoundConsumeEffect;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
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
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.gamerules.GameRules;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.event.level.BlockDropsEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod(RegionalMemes.MOD_ID)
public final class RegionalMemes {
    public static final String MOD_ID = "regional_memes";

    private static final int CICADA_DROP_ROLL = 20;
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MOD_ID);
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(MOD_ID);
    private static final DeferredRegister<CreativeModeTab> REGION_TABS =
            DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, MOD_ID);
    private static final DeferredRegister<RecipeSerializer<?>> RECIPE_SERIALIZERS =
            DeferredRegister.create(Registries.RECIPE_SERIALIZER, MOD_ID);
    private static final TagKey<Item> INGREDIENT_ITEMS = itemTag("creative_tabs/ingredients");
    private static final TagKey<Item> FUNCTIONAL_BLOCK_ITEMS = itemTag("creative_tabs/functional_blocks");

    private static final DeferredItem<Item> CICADA_NYMPH = ITEMS.registerSimpleItem("cicada_nymph",
            properties -> properties.component(DataComponents.FOOD,
                    new FoodProperties.Builder().nutrition(2).saturationModifier(0.4F).build()));
    public static final DeferredBlock<TableDumplingBlock> TABLE_DUMPLING_BLOCK = BLOCKS.registerBlock(
            "table_dumpling", TableDumplingBlock::new,
            properties -> properties.strength(0.5F).sound(SoundType.WOOL).noOcclusion());
    // Decode the filling as a template while item components are still being bound.
    public static final DeferredItem<BlockItem> TABLE_DUMPLING_ITEM = ITEMS.registerSimpleBlockItem(
            TABLE_DUMPLING_BLOCK, properties -> properties.delayedComponent(DataComponents.CONTAINER, registries ->
                    ItemContainerContents.CODEC.parse(registries.createSerializationContext(JsonOps.INSTANCE),
                            JsonParser.parseString("[{\"slot\":0,\"item\":\"minecraft:bread\"}]")).getOrThrow()));
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<TableDumplingBlockEntity>>
            TABLE_DUMPLING_BLOCK_ENTITY = BLOCK_ENTITIES.register("table_dumpling",
                    () -> new BlockEntityType<>(TableDumplingBlockEntity::new, TABLE_DUMPLING_BLOCK.get()));
    public static final DeferredHolder<RecipeSerializer<?>, RecipeSerializer<TableDumplingRecipe>>
            TABLE_DUMPLING_RECIPE = RECIPE_SERIALIZERS.register("table_dumpling", () -> TableDumplingRecipe.SERIALIZER);
    public static final DeferredItem<Item> STINKY_FISH = ITEMS.registerSimpleItem("stinky_fish",
            properties -> properties.food(new FoodProperties.Builder().nutrition(5).saturationModifier(0.6F).build()));
    public static final DeferredItem<Item> CURED_MEAT = ITEMS.registerSimpleItem("cured_meat",
            properties -> properties.food(new FoodProperties.Builder().nutrition(7).saturationModifier(0.8F).build()));
    public static final DeferredItem<Item> DIPPING_SAUCE = ITEMS.registerSimpleItem("dipping_sauce");
    public static final DeferredItem<Item> SAN_ZHI = ITEMS.registerSimpleItem("san_zhi", properties -> properties
            .food(new FoodProperties.Builder().nutrition(6).saturationModifier(0.6F).alwaysEdible().build(),
                    Consumables.defaultFood().onConsume(new DishBonus(Attributes.MAX_HEALTH, 2))
                            .onConsume(new PlaySoundConsumeEffect(BuiltInRegistries.SOUND_EVENT.wrapAsHolder(SoundEvents.BAT_AMBIENT))).build())
            .component(DataComponents.LORE, new ItemLore(List.of(Component.translatable("tooltip.regional_memes.san_zhi")))));
    public static final DeferredItem<Item> FRIED_CICADA = ITEMS.registerSimpleItem("fried_cicada",
            properties -> properties.food(new FoodProperties.Builder().nutrition(5).saturationModifier(0.6F).build()));
    public static final DeferredItem<Item> SOYBEAN_PASTE = ITEMS.registerSimpleItem("soybean_paste",
            properties -> properties.food(new FoodProperties.Builder().nutrition(2).saturationModifier(0.3F).build()));
    public static final DeferredItem<Item> SEED_OIL = ITEMS.registerSimpleItem("seed_oil",
            properties -> properties.stacksTo(16).craftRemainder(Items.GLASS_BOTTLE));
    private static final DeferredItem<Item> RAT = ITEMS.registerSimpleItem("rat", properties -> properties
            .component(DataComponents.LORE, new ItemLore(List.of(Component.translatable("tooltip.regional_memes.rat")))));
    public static final DeferredItem<Item> SOYBEAN = ITEMS.registerItem("soybean",
            properties -> new BlockItem(FoodSources.SOY_CROP.get(), properties.useItemDescriptionPrefix()));
    public static final DeferredItem<Item> SOY_SAUCE = ITEMS.registerSimpleItem("soy_sauce", p -> p.craftRemainder(Items.GLASS_BOTTLE));
    public static final DeferredItem<Item> VINEGAR = ITEMS.registerSimpleItem("vinegar", p -> p.craftRemainder(Items.GLASS_BOTTLE));
    public static final DeferredBlock<BrewingBarrelBlock> BREWING_BARREL = BLOCKS.registerBlock("brewing_barrel",
            BrewingBarrelBlock::new, properties -> properties.strength(2.5F).sound(SoundType.WOOD));
    public static final DeferredItem<BlockItem> BREWING_BARREL_ITEM = ITEMS.registerSimpleBlockItem(BREWING_BARREL);
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<BrewingBarrelBlockEntity>>
            BREWING_BARREL_ENTITY = BLOCK_ENTITIES.register("brewing_barrel",
                    () -> new BlockEntityType<>(BrewingBarrelBlockEntity::new, BREWING_BARREL.get()));
    public static final DeferredBlock<DryingRackBlock> DRYING_RACK = BLOCKS.registerBlock("drying_rack",
            DryingRackBlock::new, properties -> properties.strength(2.0F).sound(SoundType.WOOD).noOcclusion());
    public static final DeferredItem<BlockItem> DRYING_RACK_ITEM = ITEMS.registerSimpleBlockItem(DRYING_RACK);
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<DryingRackBlockEntity>>
            DRYING_RACK_ENTITY = BLOCK_ENTITIES.register("drying_rack",
                    () -> new BlockEntityType<>(DryingRackBlockEntity::new, DRYING_RACK.get()));

    public RegionalMemes(IEventBus modBus) {
        Kitchen.register(modBus);
        registerRegion("shandong", CICADA_NYMPH);
        registerRegion("northeast", STINKY_FISH);
        registerRegion("hunan", CURED_MEAT);
        registerRegion("guangdong", RAT);
        registerCategory("kitchenware", DRYING_RACK_ITEM, "creative_tabs/kitchenware");
        REGION_TABS.register(modBus);
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
        BLOCK_ENTITIES.register(modBus);
        RECIPE_SERIALIZERS.register(modBus);
        modBus.addListener(RegionalMemes::addToCreativeTab);
        NeoForge.EVENT_BUS.addListener(RegionalMemes::addCicadaDrop);
        NeoForge.EVENT_BUS.addListener(RegionalMemes::showDumplingFilling);
    }

    private static TagKey<Item> itemTag(String path) {
        return TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath(MOD_ID, path));
    }

    private static void registerRegion(String region, DeferredItem<?> icon) {
        registerCategory(region, icon, "regions/" + region);
    }

    private static void registerCategory(String region, DeferredItem<?> icon, String tagPath) {
        TagKey<Item> contents = itemTag(tagPath);
        REGION_TABS.register(region, () -> CreativeModeTab.builder()
                .title(Component.translatable("itemGroup.regional_memes." + region))
                .icon(icon::toStack)
                .displayItems((parameters, output) -> parameters.holders().lookupOrThrow(Registries.ITEM)
                        .get(contents).ifPresent(items -> items.forEach(item -> output.accept(item.value()))))
                .build());
    }

    private static void addToCreativeTab(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey().equals(CreativeModeTabs.INGREDIENTS)) {
            addTaggedItems(event, INGREDIENT_ITEMS);
        }
        if (event.getTabKey().equals(CreativeModeTabs.FOOD_AND_DRINKS)) {
            event.accept(TABLE_DUMPLING_ITEM);
            event.accept(STINKY_FISH);
            event.accept(CURED_MEAT);
            event.accept(SAN_ZHI);
            event.accept(FRIED_CICADA);
            event.accept(SOYBEAN_PASTE);
        }
        if (event.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) {
            addTaggedItems(event, FUNCTIONAL_BLOCK_ITEMS);
        }
    }

    private static void addTaggedItems(BuildCreativeModeTabContentsEvent event, TagKey<Item> contents) {
        event.getParameters().holders().lookupOrThrow(Registries.ITEM).get(contents)
                .ifPresent(items -> items.forEach(item -> event.accept(item.value())));
    }

    private static void showDumplingFilling(ItemTooltipEvent event) {
        ItemStack stack = event.getItemStack();
        if (stack.is(TABLE_DUMPLING_ITEM.get()) || stack.is(BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath(MOD_ID, "raw_dumpling")))) {
            ItemStack filling = stack.getOrDefault(DataComponents.CONTAINER, ItemContainerContents.EMPTY).copyOne();
            if (!filling.isEmpty()) {
                event.getToolTip().add(Component.translatable("tooltip.regional_memes.table_dumpling.filling", filling.getHoverName()));
            }
        }
    }

    private static void addCicadaDrop(BlockDropsEvent event) {
        if (!event.getState().is(Blocks.OAK_LEAVES)
                || !(event.getBreaker() instanceof ServerPlayer player)
                || player.preventsBlockDrops()) {
            return;
        }

        ServerLevel level = event.getLevel();
        if (!level.getGameRules().get(GameRules.BLOCK_DROPS) || level.restoringBlockSnapshots) {
            return;
        }

        BlockPos pos = event.getPos();
        if (player.getMainHandItem().is(Items.SHEARS) && !event.getState().getValue(net.minecraft.world.level.block.LeavesBlock.PERSISTENT)
                && level.getRandom().nextInt(8) == 0) {
            var twig = BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath(MOD_ID, "cicada_egg_twig"));
            var eggs = new ItemEntity(level, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, new ItemStack(twig));
            eggs.setDefaultPickUpDelay();
            event.getDrops().add(eggs);
        }
        if (level.getRandom().nextInt(CICADA_DROP_ROLL) != 0) return;
        ItemEntity drop = new ItemEntity(level, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, CICADA_NYMPH.toStack());
        drop.setDefaultPickUpDelay();
        event.getDrops().add(drop);
    }
}
