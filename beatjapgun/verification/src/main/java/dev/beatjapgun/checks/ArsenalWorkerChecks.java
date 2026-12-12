package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.AmmoPressBlock;
import dev.beatjapgun.industry.AmmoPressBlockEntity;
import dev.beatjapgun.industry.ArsenalWorker;
import dev.beatjapgun.industry.SteelFurnaceBlock;
import dev.beatjapgun.industry.SteelFurnaceBlockEntity;
import dev.beatjapgun.power.BatteryBoxBlock;
import dev.beatjapgun.power.BatteryBoxBlockEntity;
import dev.beatjapgun.power.IndustryMetrics;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.processor.ProcessorBlock;
import dev.beatjapgun.power.processor.ProcessorBlockEntity;
import dev.beatjapgun.power.processor.ProcessorKind;
import java.util.Set;
import java.util.stream.Collectors;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.gametest.framework.GameTestSequence;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;

final class ArsenalWorkerChecks {
    private static final BlockPos SITE = new BlockPos(2, 2, 2);

    private static Villager setup(GameTestHelper test, Block machine) {
        for (int x = 0; x <= 4; x++) {
            for (int z = 0; z <= 4; z++) {
                test.setBlock(new BlockPos(x, 1, z), Blocks.STONE);
                if (x == 0 || x == 4 || z == 0 || z == 4) {
                    test.setBlock(new BlockPos(x, 2, z), Blocks.STONE);
                    test.setBlock(new BlockPos(x, 3, z), Blocks.STONE);
                }
            }
        }
        test.setBlock(SITE, machine);
        test.setBlock(SITE.east(), Blocks.CHEST);
        return test.spawn(EntityTypes.VILLAGER, SITE.north());
    }

    private static GameTestSequence claim(GameTestHelper test, Villager villager) {
        var job = GlobalPos.of(test.getLevel().dimension(), test.absolutePos(SITE));
        return test.startSequence()
                .thenWaitUntil(() -> test.assertTrue(villager.getVillagerData().profession().is(ArsenalWorker.PROFESSION)
                        && villager.getBrain().getMemory(MemoryModuleType.JOB_SITE).filter(job::equals).isPresent(),
                        "The villager claims the machine through its vanilla brain"));
    }

    static void furnace(GameTestHelper test) {
        var villager = setup(test, SteelFurnaceBlock.BLOCK.get());
        var furnace = test.getBlockEntity(SITE, SteelFurnaceBlockEntity.class);
        var chest = test.getBlockEntity(SITE.east(), ChestBlockEntity.class);

        claim(test, villager)
                .thenExecute(() -> checkOffers(test, villager))
                .thenWaitUntil(() -> test.assertTrue(ArsenalWorker.activeSite(test.getLevel(), villager) != null,
                        "The worker is on duty at the claimed furnace"))
                .thenExecute(() -> {
                    var level = test.getLevel();
                    int onDuty = IndustryMetrics.snapshot(level).activeArsenalWorkers();
                    PoweredMachineBlock.setDamaged(level, furnace.getBlockPos(), true);
                    // Side automation takes fuel first. Keep recipe coal available for the worker.
                    chest.setItem(0, new ItemStack(Items.OAK_PLANKS, 3));
                    chest.setItem(1, new ItemStack(Items.IRON_INGOT));
                    chest.setItem(2, new ItemStack(Items.COAL));
                    test.assertTrue(IndustryMetrics.snapshot(level).activeArsenalWorkers() == onDuty - 1,
                            "A damaged furnace takes its worker off duty");
                })
                .thenExecuteAfter(45, () -> {
                    test.assertTrue(furnace.isEmpty() && chest.countItem(Items.IRON_INGOT) == 1,
                            "No material moves while the furnace is damaged");
                    PoweredMachineBlock.setDamaged(test.getLevel(), furnace.getBlockPos(), false);
                })
                .thenWaitUntil(() -> test.assertTrue(chest.countItem(Armory.STEEL_INGOT.get()) == 1,
                        "The worker fuels the furnace and returns the steel to the chest"))
                .thenExecute(() -> {
                    for (int i = 0; i < chest.getContainerSize(); i++) chest.setItem(i, new ItemStack(Items.COBBLESTONE, 64));
                    chest.setItem(0, new ItemStack(Items.IRON_INGOT, 64));
                    chest.setItem(1, new ItemStack(Items.COAL, 64));
                    chest.setItem(2, new ItemStack(Armory.STEEL_INGOT.get(), 64));
                })
                .thenExecuteAfter(260, () -> {
                    test.assertTrue(furnace.countItem(Items.OAK_PLANKS) == 2 && furnace.getItem(0).isEmpty()
                            && furnace.getItem(1).isEmpty() && furnace.getItem(SteelFurnaceBlockEntity.OUTPUT).isEmpty()
                            && chest.getItem(0).getCount() == 64 && chest.getItem(1).getCount() == 64,
                            "Only spare side fuel remains while the worker waits for output space");
                    chest.setItem(2, new ItemStack(Armory.STEEL_INGOT.get(), 63));
                })
                .thenWaitUntil(() -> test.assertTrue(chest.getItem(2).getCount() == 64 && chest.getItem(0).getCount() == 63,
                        "The worker resumes when there is room for one steel ingot"))
                .thenSucceed();
    }

    static void beforeTransfer(GameTestHelper test, Villager villager, int ticks) {
        var level = test.getLevel();
        test.assertTrue(ArsenalWorker.activeSite(level, villager) != null
                && Math.floorMod(test.absolutePos(SITE).hashCode() - level.getGameTime(), 10) == ticks,
                "Wait for an on-duty worker and the next machine interval");
    }

    static void workNextTick(Villager villager) {
        villager.tickCount += Math.floorMod(39 - villager.tickCount, 40);
    }

    static void power(GameTestHelper test) {
        var villager = setup(test, ProcessorBlock.OIL_REFINERY.get());
        test.setBlock(SITE.below(), BatteryBoxBlock.BLOCK.get());
        var battery = test.getBlockEntity(SITE.below(), BatteryBoxBlockEntity.class);
        var refinery = test.getBlockEntity(SITE, ProcessorBlockEntity.class);
        var chest = test.getBlockEntity(SITE.east(), ChestBlockEntity.class);
        var diesel = BuiltInRegistries.ITEM.getValue(Armory.id("diesel_bucket"));
        claim(test, villager)
                .thenWaitUntil(() -> beforeTransfer(test, villager, 5))
                .thenExecute(() -> {
                    chest.setItem(0, new ItemStack(Items.COAL, 3));
                    chest.setItem(1, new ItemStack(Items.CHARCOAL, 3));
                    chest.setItem(2, new ItemStack(Items.WATER_BUCKET));
                    workNextTick(villager);
                })
                .thenExecuteAfter(1, () -> {
                    test.assertTrue(refinery.isEmpty() && chest.countItem(Items.WATER_BUCKET) == 1,
                            "The worker leaves a complete batch in the chest without power");
                    chest.removeItem(2, 1);
                    ProcessorChecks.charge(battery, 20 * refinery.kind.fePerTick);
                })
                .thenExecuteAfter(2, () -> workNextTick(villager))
                .thenExecuteAfter(1, () -> {
                    test.assertTrue(refinery.isEmpty() && chest.countItem(Items.COAL) == 3 && chest.countItem(Items.CHARCOAL) == 3,
                            "Missing water leaves both feed stacks in the chest");
                    chest.setItem(2, new ItemStack(Items.WATER_BUCKET));
                    chest.getItem(0).grow(1);
                    workNextTick(villager);
                })
                .thenExecuteAfter(1, () -> test.assertTrue(refinery.progress() == 1 && chest.isEmpty()
                        && refinery.countItem(Items.COAL) == 4 && refinery.countItem(Items.CHARCOAL) == 3
                        && refinery.getItem(ProcessorKind.WATER).is(Items.WATER_BUCKET) && refinery.getItem(refinery.kind.output).isEmpty(),
                        "Worker loads six plus water and automation tops up the seventh unit in the same tick"))
                .thenWaitUntil(() -> test.assertTrue(refinery.progress() == 20, "Twenty paid ticks complete"))
                .thenExecuteAfter(80, () -> {
                    test.assertTrue(refinery.progress() == 20 && chest.isEmpty() && refinery.countItem(Items.COAL) == 4
                            && refinery.countItem(Items.CHARCOAL) == 3 && refinery.getItem(ProcessorKind.WATER).is(Items.WATER_BUCKET),
                            "The power cut leaves one intact batch in the correct slots");
                    ProcessorChecks.charge(battery, (refinery.kind.ticks - 20) * refinery.kind.fePerTick);
                })
                .thenWaitUntil(() -> test.assertTrue(chest.countItem(diesel) == 1, "The worker collects the finished bucket"))
                .thenExecute(() -> {
                    test.assertTrue(refinery.countItem(Items.CHARCOAL) == 1 && refinery.countItem(Items.COAL) == 0
                            && refinery.getItem(ProcessorKind.WATER).isEmpty() && refinery.getItem(refinery.kind.output).isEmpty()
                            && refinery.energyStorage().getAmountAsInt() == 0 && chest.countItem(Items.BUCKET) == 0,
                            "One finished bucket and one spare feed account for the whole batch");
                    chest.setItem(4, refinery.removeItem(1, 1));
                    test.setBlock(SITE, AmmoPressBlock.BLOCK.get());
                    chest.setItem(1, Armory.CARTRIDGE_CASE.toStack(32));
                    chest.setItem(2, new ItemStack(Items.GUNPOWDER, 6));
                    chest.setItem(3, new ItemStack(Items.IRON_NUGGET, 4));
                    ProcessorChecks.charge(battery, 300);
                })
                .thenWaitUntil(() -> test.assertTrue(chest.countItem(Armory.RIFLE_AMMO.get()) == 16,
                        "The motor finishes a single powered batch at the same job site"))
                .thenExecuteAfter(80, () -> {
                    var press = test.getBlockEntity(SITE, AmmoPressBlockEntity.class);
                    test.assertTrue(press.countItem(Armory.CARTRIDGE_CASE.get()) == 16 && press.countItem(Items.GUNPOWDER) == 3
                            && press.countItem(Items.IRON_NUGGET) == 2 && press.getItem(AmmoPressBlockEntity.OUTPUT).isEmpty()
                            && chest.countItem(Armory.RIFLE_AMMO.get()) == 16 && chest.countItem(Armory.CARTRIDGE_CASE.get()) == 0
                            && chest.countItem(Items.GUNPOWDER) == 0 && chest.countItem(Items.IRON_NUGGET) == 0,
                            "Automation stocks the next batch without granting a second motor cycle");
                    for (int i = 0; i < AmmoPressBlockEntity.OUTPUT; i++) chest.setItem(10 + i, press.removeItem(i, 64));
                    AmmoPressChecks.batches(test, SITE, battery, chest, villager);
                });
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
