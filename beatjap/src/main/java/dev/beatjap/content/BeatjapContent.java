package dev.beatjap.content;

import static net.minecraft.world.level.block.Block.box;

import dev.beatjap.Beatjap;
import dev.beatjap.fortification.SiteBlueprintItem;
import dev.beatjap.telephone.TelephoneBlock;
import dev.beatjap.telephone.TelephoneBlockEntity;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.function.UnaryOperator;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.locale.Language;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.item.equipment.EquipmentAssets;
import net.minecraft.world.item.equipment.Equippable;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.TrapDoorBlock;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour.Properties;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockSetType;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class BeatjapContent {
    private static final String MOD_ID = Beatjap.MOD_ID;
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, MOD_ID);

    public static final DeferredBlock<TelephoneBlock> FIELD_TELEPHONE = telephone("field_telephone", Shapes.or(
            box(1.7, 0, 2.2, 14.05, 4.75, 12.85), box(2.25, 4.75, 5.75, 15, 6.75, 11.5),
            box(2.5, 6.75, 8, 15, 9, 11)));
    public static final DeferredBlock<TelephoneBlock> FIELD_TELEGRAPH_SET = telephone("field_telegraph_set", Shapes.or(
            box(1, 0, 2, 15, 4.35, 14), box(2.6, 4.35, 7.6, 13.4, 9.85, 13.35),
            box(6, 4.35, 3, 8.5, 7.35, 7.6)));
    public static final DeferredItem<Item> LIANGMIN_PASS_FAKE =
            ITEMS.registerSimpleItem("liangmin_pass_fake", properties -> properties.stacksTo(1));
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<TelephoneBlockEntity>> TELEPHONE_ENTITY =
            BLOCK_ENTITIES.register("field_telephone", () -> new BlockEntityType<>(TelephoneBlockEntity::new,
                    FIELD_TELEPHONE.get(), FIELD_TELEGRAPH_SET.get()));
    public static final DeferredBlock<AmmoCrateBlock> AMMO_CRATE =
            BLOCKS.registerBlock("ammo_crate", AmmoCrateBlock::new, BeatjapContent::wood);
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<AmmoCrateBlockEntity>> AMMO_CRATE_ENTITY =
            BLOCK_ENTITIES.register("ammo_crate", () -> new BlockEntityType<>(AmmoCrateBlockEntity::new, AMMO_CRATE.get()));

    private static final List<DeferredItem<BlockItem>> BUILDING_BLOCKS = List.of(
            block("sandbag", properties -> new FacingPropBlock(properties, Shapes.block()), BeatjapContent::sandbag),
            block("sandbag_slab", SlabBlock::new, BeatjapContent::sandbag));

    private static final List<DeferredItem<SiteBlueprintItem>> BLUEPRINTS = List.of(
            blueprint("sandbag_machine_gun_shelter"), blueprint("mortar_position"), blueprint("artillery_position"));

    private static final List<DeferredItem<BlockItem>> FUNCTIONAL_BLOCKS = List.of(
            block("barbed_wire", properties -> new ShapedPropBlock(properties, Shapes.or(
                            box(1, 0, 1, 5, 16, 5), box(11, 0, 1, 15, 16, 5),
                            box(4.5, 0, 4.5, 11.5, 16, 11.5),
                            box(1, 0, 11, 5, 16, 15), box(11, 0, 11, 15, 16, 15))),
                    properties -> properties.mapColor(MapColor.METAL).strength(5.0F, 6.0F)
                            .sound(SoundType.CHAIN).noOcclusion()),
            ITEMS.registerSimpleBlockItem(AMMO_CRATE),
            block("cheval_de_frise", properties -> new ShapedPropBlock(properties, Shapes.or(
                            box(0, 6.8, 6.7, 16, 9.2, 9.3), box(2.5, 1, 1, 5.5, 15.5, 15),
                            box(10.5, 1, 1, 13.5, 15.5, 15))),
                    properties -> wood(properties).noOcclusion()),
            block("tunnel_hatch", WoodenHatchBlock::new, properties -> wood(properties).strength(3.0F).noOcclusion()),
            block("radio", properties -> new FacingPropBlock(properties, box(1, 0, 3, 15, 10.5, 13)),
                    properties -> wood(properties).noOcclusion()),
            block("gyokuon_radio", properties -> new FacingPropBlock(properties, box(1, 0, 2.5, 15, 9.75, 13)),
                    properties -> wood(properties).noOcclusion()),
            block("generalissimo_telegraph", properties -> new FacingPropBlock(properties, Shapes.or(
                            box(4.35, 0, 3.5, 15.68, 6.6, 14), box(4.25, 6.6, 4.5, 14.25, 8, 12))),
                    properties -> wood(properties).noOcclusion()),
            ITEMS.registerSimpleBlockItem(FIELD_TELEPHONE),
            ITEMS.registerSimpleBlockItem(FIELD_TELEGRAPH_SET));

    private static final List<DeferredItem<Item>> COMBAT_ITEMS = List.of(
            wearable("dongbei_floral_ghillie", EquipmentSlot.CHEST),
            wearable("hengshui_textbook_armor", EquipmentSlot.CHEST),
            wearable("imperial_delivery_vest", EquipmentSlot.CHEST),
            wearable("huayuankou_swim_ring", EquipmentSlot.CHEST),
            wearable("strategic_retreat_shoes", EquipmentSlot.FEET),
            // The art redrew these three as armour-layer helmets (assets/beatjap/equipment/<id>.json).
            wearable("m35_helmet", EquipmentSlot.HEAD), wearable("type90_helmet", EquipmentSlot.HEAD),
            wearable("douli_hat", EquipmentSlot.HEAD),
            headgear("dogfur_hat"), headgear("gm30_gas_mask"));

    private static final List<DeferredItem<Item>> TRINKETS = List.of(
            ITEMS.registerSimpleItem("puyi_work_badge"), ITEMS.registerSimpleItem("liangmin_black_card"),
            ITEMS.registerSimpleItem("jianshouqing_can"), ITEMS.registerSimpleItem("bangdream_guitar_rifle_case"),
            LIANGMIN_PASS_FAKE);

    private BeatjapContent() {}

    public static void register(IEventBus modBus) {
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
        BLOCK_ENTITIES.register(modBus);
        modBus.addListener(AmmoCrateBlockEntity::registerSupply);
        modBus.addListener(BeatjapContent::addToCreativeTab);
        NeoForge.EVENT_BUS.addListener(BeatjapContent::showItemTooltip);
    }

    private static DeferredItem<BlockItem> block(String id, Function<Properties, ? extends Block> factory,
                                                  UnaryOperator<Properties> properties) {
        return ITEMS.registerSimpleBlockItem(BLOCKS.registerBlock(id, factory, properties));
    }

    private static Properties sandbag(Properties properties) {
        return properties.mapColor(MapColor.SAND).strength(0.8F).sound(SoundType.WOOL);
    }

    private static DeferredItem<SiteBlueprintItem> blueprint(String site) {
        return ITEMS.registerItem("blueprint_" + site, properties -> new SiteBlueprintItem(properties, site),
                properties -> properties.stacksTo(1));
    }

    private static Properties wood(Properties properties) {
        return properties.mapColor(MapColor.WOOD).strength(2.0F, 3.0F).sound(SoundType.WOOD);
    }

    private static DeferredBlock<TelephoneBlock> telephone(String id, VoxelShape northShape) {
        return BLOCKS.registerBlock(id, properties -> new TelephoneBlock(properties, northShape),
                properties -> properties.mapColor(MapColor.WOOD).strength(2.5F, 3.0F).sound(SoundType.COPPER)
                        .pushReaction(PushReaction.POPPED).noOcclusion());
    }

    private static DeferredItem<Item> wearable(String id, EquipmentSlot slot) {
        return equippable(id, Equippable.builder(slot).setAsset(
                ResourceKey.create(EquipmentAssets.ROOT_ID, Identifier.fromNamespaceAndPath(MOD_ID, id))));
    }

    private static DeferredItem<Item> headgear(String id) {
        // The vanilla head layer renders the item model when there is no equipment asset.
        return equippable(id, Equippable.builder(EquipmentSlot.HEAD));
    }

    private static DeferredItem<Item> equippable(String id, Equippable.Builder equipment) {
        return ITEMS.registerSimpleItem(id, properties -> properties.stacksTo(1)
                .component(DataComponents.EQUIPPABLE, equipment.setDamageOnHurt(false).build()));
    }

    private static void addToCreativeTab(BuildCreativeModeTabContentsEvent event) {
        var tab = event.getTabKey();
        if (tab.equals(CreativeModeTabs.BUILDING_BLOCKS)) {
            BUILDING_BLOCKS.forEach(event::accept);
        } else if (tab.equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) {
            FUNCTIONAL_BLOCKS.forEach(event::accept);
            BLUEPRINTS.forEach(event::accept);
        } else if (tab.equals(CreativeModeTabs.COMBAT)) {
            COMBAT_ITEMS.forEach(event::accept);
        } else if (tab.equals(CreativeModeTabs.INGREDIENTS)) {
            TRINKETS.forEach(event::accept);
        }
    }

    private static void showItemTooltip(ItemTooltipEvent event) {
        Item item = event.getItemStack().getItem();
        if (BuiltInRegistries.ITEM.getKey(item).getNamespace().equals(MOD_ID)) {
            String key = item.getDescriptionId() + ".tooltip";
            if (Language.getInstance().has(key)) {
                event.getToolTip().add(Component.translatable(key).withStyle(ChatFormatting.GRAY));
            }
        }
    }

    private static final class FacingPropBlock extends HorizontalDirectionalBlock {
        private final Map<Direction, VoxelShape> shapes;

        private FacingPropBlock(Properties properties, VoxelShape northShape) {
            super(properties);
            shapes = Shapes.rotateHorizontal(northShape);
            registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH));
        }

        @Override
        protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
            builder.add(FACING);
        }

        @Override
        public BlockState getStateForPlacement(BlockPlaceContext context) {
            return defaultBlockState().setValue(FACING, context.getHorizontalDirection().getOpposite());
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
            return shapes.get(state.getValue(FACING));
        }
    }

    private static final class ShapedPropBlock extends Block {
        private final VoxelShape shape;

        private ShapedPropBlock(Properties properties, VoxelShape shape) {
            super(properties);
            this.shape = shape;
        }

        @Override
        protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
            return shape;
        }
    }

    private static final class WoodenHatchBlock extends TrapDoorBlock {
        private WoodenHatchBlock(Properties properties) {
            super(BlockSetType.OAK, properties);
        }
    }
}
