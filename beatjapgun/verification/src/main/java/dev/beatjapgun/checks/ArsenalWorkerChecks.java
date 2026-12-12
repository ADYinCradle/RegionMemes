package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.ArsenalWorker;
import dev.beatjapgun.industry.SteelFurnaceBlock;
import dev.beatjapgun.industry.SteelFurnaceBlockEntity;
import dev.beatjapgun.power.IndustryMetrics;
import java.util.Set;
import java.util.stream.Collectors;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;

final class ArsenalWorkerChecks {
    static void furnace(GameTestHelper test) {
        var furnacePos = new BlockPos(2, 2, 2);
        var chestPos = furnacePos.east();
        for (int x = 0; x <= 4; x++) {
            for (int z = 0; z <= 4; z++) {
                test.setBlock(new BlockPos(x, 1, z), Blocks.STONE);
                if (x == 0 || x == 4 || z == 0 || z == 4) {
                    test.setBlock(new BlockPos(x, 2, z), Blocks.STONE);
                    test.setBlock(new BlockPos(x, 3, z), Blocks.STONE);
                }
            }
        }
        test.setBlock(furnacePos, SteelFurnaceBlock.BLOCK.get());
        test.setBlock(chestPos, Blocks.CHEST);
        var furnace = test.getBlockEntity(furnacePos, SteelFurnaceBlockEntity.class);
        var chest = test.getBlockEntity(chestPos, ChestBlockEntity.class);
        chest.setItem(0, new ItemStack(Items.IRON_INGOT));
        chest.setItem(1, new ItemStack(Items.COAL));
        chest.setItem(2, new ItemStack(Items.OAK_PLANKS));
        var villager = test.spawn(EntityTypes.VILLAGER, furnacePos.north());
        var job = GlobalPos.of(test.getLevel().dimension(), test.absolutePos(furnacePos));

        test.startSequence()
                .thenWaitUntil(() -> test.assertTrue(villager.getVillagerData().profession().is(ArsenalWorker.PROFESSION)
                        && villager.getBrain().getMemory(MemoryModuleType.JOB_SITE).filter(job::equals).isPresent(),
                        "The villager claims the furnace through its vanilla brain"))
                .thenExecute(() -> checkOffers(test, villager))
                .thenWaitUntil(() -> test.assertTrue(IndustryMetrics.snapshot(test.getLevel()).activeArsenalWorkers() == 1,
                        "The worker counts when on duty at the claimed furnace"))
                .thenWaitUntil(() -> test.assertTrue(chest.countItem(Armory.STEEL_INGOT.get()) == 1,
                        "The worker fuels the furnace and returns the steel to the chest"))
                .thenExecute(() -> {
                    for (int i = 0; i < chest.getContainerSize(); i++) chest.setItem(i, new ItemStack(Items.COBBLESTONE, 64));
                    chest.setItem(0, new ItemStack(Items.IRON_INGOT, 64));
                    chest.setItem(1, new ItemStack(Items.COAL, 64));
                    chest.setItem(2, new ItemStack(Armory.STEEL_INGOT.get(), 64));
                })
                .thenExecuteAfter(260, () -> {
                    test.assertTrue(furnace.isEmpty() && chest.getItem(0).getCount() == 64 && chest.getItem(1).getCount() == 64,
                            "The worker leaves supplies untouched while the chest is full");
                    chest.setItem(2, new ItemStack(Armory.STEEL_INGOT.get(), 63));
                })
                .thenWaitUntil(() -> test.assertTrue(chest.getItem(2).getCount() == 64 && chest.getItem(0).getCount() == 63,
                        "The worker resumes when there is room for one steel ingot"))
                .thenSucceed();
    }

    private static void checkOffers(GameTestHelper test, Villager villager) {
        var offers = villager.getOffers();
        var blueprints = offers.stream().map(offer -> offer.getResult())
                .filter(stack -> stack.is(Armory.GUN_BLUEPRINT.get()))
                .map(stack -> stack.get(Armory.BLUEPRINT_GUN.get())).collect(Collectors.toSet());
        var sword = BuiltInRegistries.ITEM.getValue(Armory.id("huangpu_sword"));
        test.assertTrue(offers.size() == 7 && blueprints.equals(Set.of("bergmann_mp18", "czech_zb26"))
                        && offers.stream().anyMatch(offer -> offer.getResult().is(sword))
                        && offers.stream().anyMatch(offer -> offer.getBaseCostA().is(Items.IRON_INGOT))
                        && offers.stream().anyMatch(offer -> offer.getBaseCostA().is(Items.COAL))
                        && offers.stream().anyMatch(offer -> offer.getResult().is(Armory.STEEL_INGOT.get()))
                        && offers.stream().anyMatch(offer -> offer.getResult().is(Armory.ORDNANCE_UPGRADE_TEMPLATE.get())),
                "Outside a base the arsenal worker adds only the Huangpu sword to the six existing trades");
    }
}
