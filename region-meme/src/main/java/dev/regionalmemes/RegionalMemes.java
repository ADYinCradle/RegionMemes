package dev.regionalmemes;

import com.google.gson.JsonParser;
import com.mojang.serialization.JsonOps;
import dev.regionalmemes.dumpling.TableDumplingBlock;
import dev.regionalmemes.dumpling.TableDumplingBlockEntity;
import dev.regionalmemes.dumpling.TableDumplingRecipe;
import dev.regionalmemes.drying.DryingRackBlock;
import dev.regionalmemes.drying.DryingRackBlockEntity;
import dev.regionalmemes.humor.Humor;
import dev.regionalmemes.humor.RecentEvents;
import dev.regionalmemes.humor.Region;
import dev.regionalmemes.humor.Village;
import java.util.List;
import java.util.Optional;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.locale.Language;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.tags.TagKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ShieldItem;
import net.minecraft.world.item.component.BlocksAttacks;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.item.crafting.RecipeSerializer;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.Tags;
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

    public static Optional<Village> villageAt(ServerLevel level, BlockPos pos) {
        return Humor.villageAt(level, pos);
    }

    public static Optional<Identifier> regionOf(Villager villager) {
        return Humor.regionOf(villager);
    }

    public static Optional<Region> region(HolderLookup.Provider registries, Identifier id) {
        return Humor.region(registries, id);
    }

    public static void recordRecentEvent(ServerLevel level, Identifier event, String name) {
        RecentEvents.record(level, event, name);
    }

    private static final int CICADA_DROP_ROLL = 20;
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MOD_ID);
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(MOD_ID);
    private static final DeferredRegister<CreativeModeTab> REGION_TABS =
            DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, MOD_ID);
    private static final DeferredRegister<RecipeSerializer<?>> RECIPE_SERIALIZERS =
            DeferredRegister.create(Registries.RECIPE_SERIALIZER, MOD_ID);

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
    private static final DeferredItem<Item> RAT = ITEMS.registerSimpleItem("rat");
    public static final DeferredBlock<DryingRackBlock> DRYING_RACK = BLOCKS.registerBlock("drying_rack",
            DryingRackBlock::new, properties -> properties.strength(2.0F).sound(SoundType.WOOD).noOcclusion());
    public static final DeferredItem<BlockItem> DRYING_RACK_ITEM = ITEMS.registerSimpleBlockItem(DRYING_RACK);
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<DryingRackBlockEntity>>
            DRYING_RACK_ENTITY = BLOCK_ENTITIES.register("drying_rack",
                    () -> new BlockEntityType<>(DryingRackBlockEntity::new, DRYING_RACK.get()));
    private static final DeferredItem<ShieldItem> MANHOLE_SHIELD = ITEMS.registerItem("manhole_shield", ShieldItem::new,
            properties -> properties.durability(336).repairable(Tags.Items.INGOTS_IRON)
                    .equippableUnswappable(EquipmentSlot.OFFHAND)
                    .delayedComponent(DataComponents.BLOCKS_ATTACKS, registries -> new BlocksAttacks(0.25F, 1.0F,
                            List.of(new BlocksAttacks.DamageReduction(90.0F, Optional.empty(), 0.0F, 1.0F)),
                            new BlocksAttacks.ItemDamageFunction(3.0F, 1.0F, 1.0F),
                            Optional.of(registries.getOrThrow(DamageTypeTags.BYPASSES_SHIELD)),
                            Optional.of(SoundEvents.SHIELD_BLOCK), Optional.of(SoundEvents.SHIELD_BREAK)))
                    .component(DataComponents.BREAK_SOUND, SoundEvents.SHIELD_BREAK));
    private static final DeferredBlock<ShandongHeadTableBlock> SHANDONG_HEAD_TABLE = BLOCKS.registerBlock(
            "shandong_head_table", ShandongHeadTableBlock::new,
            properties -> properties.strength(2.0F, 3.0F).sound(SoundType.WOOD).noOcclusion()
                    .pushReaction(PushReaction.POPPED));
    private static final DeferredItem<BlockItem> SHANDONG_HEAD_TABLE_ITEM = ITEMS.registerSimpleBlockItem(SHANDONG_HEAD_TABLE);
    private static final DeferredBlock<FacingDecorationBlock> CHENGDU_DOUBLE_BEDROLL = BLOCKS.registerBlock(
            "chengdu_double_bedroll", properties -> new FacingDecorationBlock(properties, Block.box(1, 0, 0.5, 15, 2, 15.5)),
            properties -> properties.strength(0.8F).sound(SoundType.WOOL).noOcclusion());
    private static final DeferredItem<BlockItem> CHENGDU_DOUBLE_BEDROLL_ITEM = ITEMS.registerSimpleBlockItem(CHENGDU_DOUBLE_BEDROLL);
    private static final DeferredItem<Item> SCRAP_IRON = ITEMS.registerSimpleItem("scrap_iron");
    private static final DeferredBlock<Block> CRACKED_STONE_WALL = BLOCKS.registerSimpleBlock(
            "cracked_stone_brick_wall_block", properties -> properties.strength(1.5F, 6).requiresCorrectToolForDrops());
    private static final DeferredBlock<Block> CRACKED_PLANK_WALL = BLOCKS.registerSimpleBlock(
            "cracked_plank_wall_block", properties -> properties.strength(2, 3).sound(SoundType.WOOD).ignitedByLava());
    private static final DeferredBlock<GraffitiBlock> FAKE_ID_GRAFFITI = BLOCKS.registerBlock(
            "fake_id_graffiti", GraffitiBlock::new, properties -> properties.strength(0.2F).noCollision().noOcclusion()
                    .pushReaction(PushReaction.POPPED));
    private static final DeferredItem<BlockItem> CRACKED_STONE_WALL_ITEM = ITEMS.registerSimpleBlockItem(CRACKED_STONE_WALL);
    private static final DeferredItem<BlockItem> CRACKED_PLANK_WALL_ITEM = ITEMS.registerSimpleBlockItem(CRACKED_PLANK_WALL);
    private static final DeferredItem<BlockItem> FAKE_ID_GRAFFITI_ITEM = ITEMS.registerSimpleBlockItem(FAKE_ID_GRAFFITI);

    public RegionalMemes(IEventBus modBus, ModContainer container) {
        Humor.register(modBus, container);
        dev.regionalmemes.humor.HumorItems.register(modBus, RegionalMemes::registerRegion);
        registerRegion("shandong", CICADA_NYMPH);
        registerRegion("northeast", STINKY_FISH);
        registerRegion("hunan", CURED_MEAT);
        registerRegion("guangdong", RAT);
        registerRegion("henan", MANHOLE_SHIELD);
        registerRegion("sichuan", CHENGDU_DOUBLE_BEDROLL_ITEM);
        registerRegion("shanxi", CRACKED_STONE_WALL_ITEM);
        registerRegion("xinhua", FAKE_ID_GRAFFITI_ITEM);
        REGION_TABS.register(modBus);
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
        BLOCK_ENTITIES.register(modBus);
        RECIPE_SERIALIZERS.register(modBus);
        modBus.addListener(RegionalMemes::addToCreativeTab);
        NeoForge.EVENT_BUS.addListener(RegionalMemes::addCicadaDrop);
        NeoForge.EVENT_BUS.addListener(RegionalMemes::showItemTooltip);
    }

    private static void registerRegion(String region, DeferredItem<?> icon) {
        TagKey<Item> contents = TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath(MOD_ID, "regions/" + region));
        REGION_TABS.register(region, () -> CreativeModeTab.builder()
                .title(Component.translatable("itemGroup.regional_memes." + region))
                .icon(icon::toStack)
                .displayItems((parameters, output) -> parameters.holders().lookupOrThrow(Registries.ITEM)
                        .get(contents).ifPresent(items -> items.forEach(item -> output.accept(item.value()))))
                .build());
    }

    private static void addToCreativeTab(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey().equals(CreativeModeTabs.INGREDIENTS)) {
            event.accept(CICADA_NYMPH);
        }
        if (event.getTabKey().equals(CreativeModeTabs.FOOD_AND_DRINKS)) {
            event.accept(TABLE_DUMPLING_ITEM);
            event.accept(STINKY_FISH);
            event.accept(CURED_MEAT);
        }
        if (event.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) {
            event.accept(DRYING_RACK_ITEM);
            event.accept(SHANDONG_HEAD_TABLE_ITEM);
            event.accept(CHENGDU_DOUBLE_BEDROLL_ITEM);
        }
        if (event.getTabKey().equals(CreativeModeTabs.COMBAT)) {
            event.accept(MANHOLE_SHIELD);
        }
    }

    private static void showItemTooltip(ItemTooltipEvent event) {
        ItemStack stack = event.getItemStack();
        Item item = stack.getItem();
        if (BuiltInRegistries.ITEM.getKey(item).getNamespace().equals(MOD_ID)) {
            String key = item.getDescriptionId() + ".tooltip";
            if (Language.getInstance().has(key)) {
                event.getToolTip().add(Component.translatable(key).withStyle(ChatFormatting.GRAY));
            }
        }
        if (stack.is(TABLE_DUMPLING_ITEM.get())) {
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
        if (!level.getGameRules().get(GameRules.BLOCK_DROPS) || level.restoringBlockSnapshots
                || level.getRandom().nextInt(CICADA_DROP_ROLL) != 0) {
            return;
        }

        BlockPos pos = event.getPos();
        ItemEntity drop = new ItemEntity(level, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, CICADA_NYMPH.toStack());
        drop.setDefaultPickUpDelay();
        event.getDrops().add(drop);
    }
}
