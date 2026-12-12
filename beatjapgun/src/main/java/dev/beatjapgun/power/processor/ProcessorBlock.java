package dev.beatjapgun.power.processor;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.PoweredMachineBlockEntity;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Containers;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.PushReaction;
import net.minecraft.world.phys.BlockHitResult;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.capabilities.RegisterCapabilitiesEvent;
import net.neoforged.neoforge.common.extensions.IMenuTypeExtension;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.transfer.item.WorldlyContainerWrapper;

public final class ProcessorBlock extends PoweredMachineBlock {
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(BeatjapGun.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(BeatjapGun.MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> ENTITIES =
            DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, BeatjapGun.MOD_ID);
    private static final DeferredRegister<MenuType<?>> MENUS = DeferredRegister.create(Registries.MENU, BeatjapGun.MOD_ID);

    public static final DeferredBlock<ProcessorBlock> ARC_FURNACE = register(ProcessorKind.ARC_FURNACE);
    public static final DeferredBlock<ProcessorBlock> PLATE_PRESS = register(ProcessorKind.PLATE_PRESS);
    public static final DeferredBlock<ProcessorBlock> VEHICLE_PART_PRESS = register(ProcessorKind.VEHICLE_PART_PRESS);
    public static final DeferredBlock<ProcessorBlock> OIL_REFINERY = register(ProcessorKind.OIL_REFINERY);
    static final DeferredHolder<BlockEntityType<?>, BlockEntityType<ProcessorBlockEntity>> ENTITY =
            ENTITIES.register("processor", () -> new BlockEntityType<>(ProcessorBlockEntity::new,
                    Set.of(ARC_FURNACE.get(), PLATE_PRESS.get(), VEHICLE_PART_PRESS.get(), OIL_REFINERY.get())));
    public static final DeferredHolder<MenuType<?>, MenuType<ProcessorMenu>> MENU =
            MENUS.register("processor", () -> IMenuTypeExtension.create(ProcessorMenu::new));

    final ProcessorKind kind;

    private static DeferredBlock<ProcessorBlock> register(ProcessorKind kind) {
        var block = BLOCKS.registerBlock(kind.id, p -> new ProcessorBlock(p, kind), p -> p.strength(3.5F)
                .sound(SoundType.METAL).noOcclusion().requiresCorrectToolForDrops().pushReaction(PushReaction.IMMOVEABLE));
        ITEMS.registerSimpleBlockItem(block);
        return block;
    }

    public static void register(IEventBus bus) {
        BLOCKS.register(bus);
        ITEMS.register(bus);
        ENTITIES.register(bus);
        MENUS.register(bus);
        PoweredMachineBlockEntity.registerEnergy(bus, ENTITY);
        bus.addListener((RegisterCapabilitiesEvent e) ->
                e.registerBlockEntity(Capabilities.Item.BLOCK, ENTITY.get(), WorldlyContainerWrapper::new));
        bus.addListener((BuildCreativeModeTabContentsEvent e) -> {
            if (e.getTabKey().equals(CreativeModeTabs.FUNCTIONAL_BLOCKS)) ITEMS.getEntries().forEach(item -> e.accept(item.get()));
        });
    }

    private ProcessorBlock(Properties properties, ProcessorKind kind) {
        super(properties);
        this.kind = kind;
    }

    @Override protected BlockEntityType<ProcessorBlockEntity> machineType() { return ENTITY.get(); }

    @Override public ProcessorBlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new ProcessorBlockEntity(pos, state);
    }

    @Override protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player,
            BlockHitResult hit) {
        if (!level.isClientSide()) player.openMenu(getMenuProvider(state, level, pos));
        return InteractionResult.SUCCESS;
    }

    @Override protected boolean hasAnalogOutputSignal(BlockState state) { return true; }

    @Override protected int getAnalogOutputSignal(BlockState state, Level level, BlockPos pos, Direction side) {
        return level.getBlockEntity(pos) instanceof ProcessorBlockEntity machine ? machine.comparatorSignal() : 0;
    }

    @Override protected void affectNeighborsAfterRemoval(BlockState state, ServerLevel level, BlockPos pos, boolean moved) {
        super.affectNeighborsAfterRemoval(state, level, pos, moved);
        Containers.updateNeighboursAfterDestroy(state, level, pos);
    }
}
