package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.ArsenalWorker;
import dev.beatjapgun.industry.Quartermaster;
import io.netty.channel.embedded.EmbeddedChannel;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.Connection;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.network.protocol.game.ClientboundSystemChatPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.server.network.ServerGamePacketListenerImpl;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;

final class QuartermasterChecks {
    private static final Map<String, Integer> PRICES = Map.of("maxim_type24", 60, "mortar_82", 80,
            "bofors_75mm_mountain_gun", 120, "pak36", 100, "sfh18", 200);

    static void run(GameTestHelper test) {
        var site = new BlockPos(2, 2, 2);
        for (var p : BlockPos.betweenClosed(new BlockPos(0, 1, 0), new BlockPos(4, 3, 4))) {
            if (p.getY() == 1 || p.getX() == 0 || p.getX() == 4 || p.getZ() == 0 || p.getZ() == 4)
                test.setBlock(p, Blocks.STONE);
        }
        test.setBlock(site, Armory.WORKSHOP.get());
        var job = GlobalPos.of(test.getLevel().dimension(), test.absolutePos(site));
        var villager = test.spawn(EntityTypes.VILLAGER, site.north());
        test.startSequence()
                .thenWaitUntil(() -> test.assertTrue(villager.getVillagerData().profession().is(Quartermaster.PROFESSION)
                        && villager.getBrain().getMemory(MemoryModuleType.JOB_SITE).filter(job::equals).isPresent(),
                        "An unemployed villager claims the workshop"))
                .thenExecute(() -> trade(test, villager))
                .thenSucceed();
    }

    private static void trade(GameTestHelper test, Villager villager) {
        var blocked = TagKey.create(Registries.VILLAGER_PROFESSION, Identifier.parse("beatjap:not_recruitable"));
        test.assertTrue(villager.getVillagerData().profession().is(blocked)
                        && ArsenalWorker.activeSite(test.getLevel(), villager) == null,
                "The quartermaster is neither recruitable nor an active arsenal worker");

        var player = (ServerPlayer) test.makeMockServerPlayer(GameType.SURVIVAL);
        var connection = new Connection(PacketFlow.SERVERBOUND);
        var channel = new EmbeddedChannel(connection);
        try {
            new ServerGamePacketListenerImpl(test.getLevel().getServer(), connection, player,
                    CommonListenerCookie.createInitial(player.getGameProfile(), false));
            player.snapTo(villager.position().add(1, 0, 0));
            if (ModList.get().isLoaded("beatjap")) {
                player.setShiftKeyDown(true);
                player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.EMERALD, 3));
                player.interactOn(villager, InteractionHand.MAIN_HAND, Vec3.ZERO);
                channel.flushOutbound();
                test.assertTrue(villager.isAlive() && player.getMainHandItem().getCount() == 3
                                && channel.outboundMessages().stream().anyMatch(packet -> packet instanceof ClientboundSystemChatPacket chat
                                && chat.content().equals(Component.translatable("recruit.beatjap.profession_blocked"))),
                        "Beatjap blocks recruitment without charging the player");
                player.setShiftKeyDown(false);
            }
            player.addEffect(new MobEffectInstance(MobEffects.HERO_OF_THE_VILLAGE, 200));
            player.interactOn(villager, InteractionHand.MAIN_HAND, Vec3.ZERO);
            test.assertTrue(player.containerMenu instanceof MerchantMenu, "A survival player can trade without a faction");
            var menu = (MerchantMenu) player.containerMenu;
            checkPrices(test, menu);
            buy(test, menu, player);
            player.closeContainer();
        } finally {
            channel.finishAndReleaseAll();
        }
    }

    private static void checkPrices(GameTestHelper test, MerchantMenu menu) {
        var offers = menu.getOffers();
        test.assertTrue(offers.size() == PRICES.size(), "All five trades unlock at novice level");
        PRICES.forEach((id, price) -> {
            var item = new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id(id)));
            var first = price <= 64 ? new ItemStack(Items.EMERALD, price) : new ItemStack(Items.EMERALD_BLOCK, price / 9);
            var second = price <= 64 ? ItemStack.EMPTY : new ItemStack(Items.EMERALD, price % 9);
            test.assertTrue(offers.stream().anyMatch(offer -> ItemStack.matches(item, offer.getResult())
                            && ItemStack.matches(first, offer.getCostA()) && ItemStack.matches(second, offer.getCostB())
                            && offer.getPriceMultiplier() == 0),
                    "Expected one unmodified " + id + " for a fixed " + price + " silver dollars");
        });
    }

    private static void buy(GameTestHelper test, MerchantMenu menu, ServerPlayer player) {
        var item = BuiltInRegistries.ITEM.getValue(Armory.id("mortar_82"));
        var offer = menu.getOffers().stream().filter(o -> o.getResult().is(item)).findFirst().orElseThrow();
        menu.setSelectionHint(menu.getOffers().indexOf(offer));
        var blocks = menu.getSlot(0);
        var gems = menu.getSlot(1);
        blocks.set(new ItemStack(Items.EMERALD_BLOCK, 8));
        gems.set(new ItemStack(Items.EMERALD, 7));
        test.assertFalse(menu.getSlot(2).hasItem(), "79 silver dollars cannot buy the 80-dollar item");
        gems.set(new ItemStack(Items.EMERALD, 8));
        menu.clicked(2, 0, ContainerInput.QUICK_MOVE, player);
        test.assertTrue(!blocks.hasItem() && !gems.hasItem() && !menu.getSlot(2).hasItem()
                        && player.getInventory().countItem(item) == 1 && offer.getUses() == 1,
                "One purchase consumes both stacks and delivers exactly one item");
    }
}
