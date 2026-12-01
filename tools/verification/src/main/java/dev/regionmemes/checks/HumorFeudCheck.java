package dev.regionmemes.checks;

import dev.regionalmemes.humor.Humor;
import dev.regionalmemes.humor.Village;
import dev.regionalmemes.humor.Villages;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.inventory.MerchantMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.item.trading.MerchantOffers;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.storage.LevelData;
import net.minecraft.world.phys.Vec3;

final class HumorFeudCheck {
    static void run(GameTestHelper test) {
        var level = test.getLevel();
        var shanghai = test.absolutePos(new BlockPos(2, 2, 1));
        var subei = test.absolutePos(new BlockPos(4, 2, 1));
        village(level, shanghai, "shanghai");
        village(level, subei, "subei");
        var trader = test.spawnWithNoFreeWill(EntityTypes.VILLAGER, new BlockPos(2, 2, 1));
        var offers = new MerchantOffers();
        offers.add(new MerchantOffer(new ItemCost(Items.EMERALD, 4), new ItemStack(Items.BREAD), 16, 1, 0));
        trader.setOffers(offers);

        var player = test.makeMockServerPlayerInLevel();
        try {
            player.setPos(test.absoluteVec(new Vec3(3.5, 2, 1.5)));
            respawn(level, player, subei);
            trader.mobInteract(player, InteractionHand.MAIN_HAND);
            test.assertTrue(!(player.containerMenu instanceof MerchantMenu), "Shanghai traded with a player whose spawn is in Subei");

            respawn(level, player, shanghai);
            trader.mobInteract(player, InteractionHand.MAIN_HAND);
            test.assertTrue(player.containerMenu instanceof MerchantMenu menu && !menu.getOffers().isEmpty(),
                    "Changing the respawn point out of Subei should allow the same trade");
        } finally {
            player.closeContainer();
            player.discard();
        }
        test.succeed();
    }

    private static void village(ServerLevel level, BlockPos center, String region) {
        var id = new Village.Id(Identifier.fromNamespaceAndPath("regionmemes_checks", "feud_" + region),
                ChunkPos.containing(center));
        Villages.get(level).register(level, id, BoundingBox.fromCorners(center.offset(0, -1, -1), center.offset(0, 1, 1)))
                .orElseThrow().setRegion(level, Humor.id(region));
    }

    private static void respawn(ServerLevel level, ServerPlayer player, BlockPos pos) {
        player.setRespawnPosition(new ServerPlayer.RespawnConfig(
                LevelData.RespawnData.of(level.dimension(), pos, 0, 0), false), false);
    }

    private HumorFeudCheck() {}
}
