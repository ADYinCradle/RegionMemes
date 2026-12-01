package dev.regionalmemes.humor;

import dev.regionalmemes.RegionalMemes;
import java.util.function.BiConsumer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.util.Prediction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.food.Foods;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.Consumables;
import net.minecraft.world.item.consume_effects.ApplyStatusEffectsConsumeEffect;
import net.minecraft.world.item.equipment.ArmorMaterials;
import net.minecraft.world.item.equipment.ArmorType;
import net.minecraft.world.item.equipment.EquipmentAssets;
import net.minecraft.world.item.equipment.Equippable;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.block.sounds.AmbientLeavesBlockSoundPlayer;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class HumorItems {
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(RegionalMemes.MOD_ID);
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(RegionalMemes.MOD_ID);
    private static final DeferredRegister<MobEffect> EFFECTS = DeferredRegister.create(Registries.MOB_EFFECT, RegionalMemes.MOD_ID);
    static final DeferredHolder<MobEffect, MobEffect> HALLUCINATIONS =
            EFFECTS.register("jianshouqing_hallucinations", Hallucinations::new);

    private static final DeferredItem<Item> PUTIAN_BOOTS = ITEMS.registerSimpleItem("putian_boots",
            properties -> properties.humanoidArmor(ArmorMaterials.LEATHER, ArmorType.BOOTS)
                    .durability(ArmorType.BOOTS.getDurability(ArmorMaterials.DIAMOND.durability()) / 10)
                    .component(DataComponents.EQUIPPABLE, Equippable.builder(EquipmentSlot.FEET)
                            .setEquipSound(ArmorMaterials.LEATHER.equipSound()).setAsset(EquipmentAssets.DIAMOND).build()));
    private static final DeferredItem<Item> JIANSHOUQING_STIR_FRY = ITEMS.registerSimpleItem("jianshouqing_stir_fry",
            properties -> properties.component(DataComponents.FOOD, Foods.COOKED_PORKCHOP)
                    .delayedComponent(DataComponents.CONSUMABLE, registries -> Consumables.defaultFood()
                            .onConsume(new ApplyStatusEffectsConsumeEffect(
                                    new MobEffectInstance(HALLUCINATIONS.getDelegate(), 60 * 20, 0, false, false, true)))
                            .build()));
    private static final DeferredItem<Item> GOODS_CRATE = ITEMS.registerItem("goods_crate", GoodsCrate::new);
    private static final DeferredItem<Item> SCAM_NOTE = ITEMS.registerSimpleItem("scam_note");
    static final DeferredItem<Item> SHRIMP_PLATTER = ITEMS.registerSimpleItem("shrimp_platter",
            properties -> properties.food(Foods.COOKED_COD));
    static final DeferredItem<Item> LAOHUO_SOUP = ITEMS.registerSimpleItem("laohuo_soup",
            properties -> properties.stacksTo(1).food(Foods.RABBIT_STEW).usingConvertsTo(Items.BOWL));
    static final DeferredItem<Item> QIN_BRICK = ITEMS.registerSimpleItem("qin_brick");
    static final DeferredItem<Item> MANGO = ITEMS.registerSimpleItem("mango", properties -> properties.food(Foods.APPLE));
    static final DeferredBlock<Block> POTTERY_JAR = BLOCKS.registerBlock("pottery_jar", Jar::new,
            properties -> properties.strength(.4F).sound(SoundType.DECORATED_POT).noOcclusion());
    static final DeferredBlock<LeavesBlock> MANGO_LEAVES = BLOCKS.registerBlock("mango_leaves", HumorItems::mangoLeaves,
            () -> BlockBehaviour.Properties.ofFullCopy(Blocks.OAK_LEAVES));
    static final DeferredBlock<LeavesBlock> MANGO_FRUIT_LEAVES = BLOCKS.registerBlock("mango_fruit_leaves", HumorItems::mangoLeaves,
            () -> BlockBehaviour.Properties.ofFullCopy(Blocks.OAK_LEAVES));
    private static final DeferredItem<?> POTTERY_JAR_ITEM = ITEMS.registerSimpleBlockItem(POTTERY_JAR);
    private static final DeferredItem<?> MANGO_LEAVES_ITEM = ITEMS.registerSimpleBlockItem(MANGO_LEAVES);
    private static final DeferredItem<?> MANGO_FRUIT_LEAVES_ITEM = ITEMS.registerSimpleBlockItem(MANGO_FRUIT_LEAVES);

    private HumorItems() {}

    static void nameChest(ChestBlockEntity chest, String key) {
        var stack = new ItemStack(Items.CHEST);
        stack.set(DataComponents.CUSTOM_NAME, Component.translatable(key));
        chest.applyComponentsFromItemStack(stack);
    }

    public static void register(IEventBus modBus, BiConsumer<String, DeferredItem<?>> registerRegion) {
        EFFECTS.register(modBus);
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
        registerRegion.accept("fujian", PUTIAN_BOOTS);
        registerRegion.accept("yunnan", JIANSHOUQING_STIR_FRY);
        registerRegion.accept("shaanxi", QIN_BRICK);
        registerRegion.accept("hainan", MANGO);
        modBus.addListener(HumorItems::addToCreativeTab);
    }

    private static void addToCreativeTab(BuildCreativeModeTabContentsEvent event) {
        if (event.getTabKey().equals(CreativeModeTabs.COMBAT)) {
            event.accept(PUTIAN_BOOTS);
        }
        if (event.getTabKey().equals(CreativeModeTabs.FOOD_AND_DRINKS)) {
            event.accept(JIANSHOUQING_STIR_FRY);
            event.accept(SHRIMP_PLATTER);
            event.accept(LAOHUO_SOUP);
            event.accept(MANGO);
        }
        if (event.getTabKey().equals(CreativeModeTabs.NATURAL_BLOCKS)) {
            event.accept(MANGO_LEAVES_ITEM);
            event.accept(MANGO_FRUIT_LEAVES_ITEM);
        }
        if (event.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) {
            event.accept(POTTERY_JAR_ITEM);
        }
    }

    private static LeavesBlock mangoLeaves(BlockBehaviour.Properties properties) {
        return new LeavesBlock(AmbientLeavesBlockSoundPlayer.noAmbientSound(), properties);
    }

    private static final class Jar extends Block {
        private static final VoxelShape SHAPE = Block.box(2, 0, 2, 14, 14, 14);

        private Jar(Properties properties) { super(properties); }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
            return SHAPE;
        }
    }

    private static final class GoodsCrate extends Item {
        private GoodsCrate(Properties properties) { super(properties); }

        @Override
        public InteractionResult use(Level level, Player player, InteractionHand hand) {
            if (level.isClientSide()) return InteractionResult.SUCCESS;
            var crate = player.getItemInHand(hand);
            crate.shrink(1);
            player.getInventory().placeItemBackInInventory(SCAM_NOTE.toStack(), Prediction.SERVER_ONLY);
            return InteractionResult.SUCCESS_SERVER;
        }
    }

    private static final class Hallucinations extends MobEffect {
        private Hallucinations() {
            super(MobEffectCategory.HARMFUL, 0x551D4A);
        }
    }
}
