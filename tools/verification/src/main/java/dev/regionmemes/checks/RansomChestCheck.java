package dev.regionmemes.checks;

import dev.regionalmemes.humor.Humor;
import dev.regionalmemes.humor.Village;
import dev.regionalmemes.humor.Villages;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.phys.Vec3;

final class RansomChestCheck {
    static void run(GameTestHelper test) {
        var level = test.getLevel();
        var spot = new BlockPos(2, 2, 2);
        test.setBlock(spot.below(), Blocks.GRASS_BLOCK);
        test.setBlock(spot, Blocks.AIR);
        test.setBlock(spot.above(), Blocks.AIR);
        // The arena's barrier ceiling would hide the grass from the surface heightmap.
        test.setBlock(spot.above(2), Blocks.AIR);
        var target = test.absolutePos(spot);
        var id = new Village.Id(Identifier.parse("regionmemes_checks:ransom_chest_fixture"), ChunkPos.containing(target)); // own id: see HumorTalkCheck
        var village = Villages.get(level).register(level, id, BoundingBox.fromCorners(target.below(), target.above())).orElseThrow();
        test.assertTrue(village.setRegion(level, Humor.id("henan")), "Could not configure the Zhumadian scenario");

        var neighbor = new BlockPos(4, 2, 4);
        test.setBlock(neighbor, Blocks.CHEST);
        var ordinary = (ChestBlockEntity) level.getBlockEntity(test.absolutePos(neighbor));
        ordinary.setItem(0, new ItemStack(Items.EMERALD, 20));
        var player = test.makeMockServerPlayerInLevel();
        player.setPos(test.absoluteVec(new Vec3(3.5, 2, 2.5)));

        test.runAfterDelay(24, () -> {
            try {
                if (!(level.getBlockEntity(target) instanceof ChestBlockEntity trap)) {
                    throw test.assertionException("A nearby visit did not place the ransom chest");
                }
                player.getInventory().setItem(0, new ItemStack(Items.EMERALD, 20));
                player.openMenu(trap);
                if (!(player.containerMenu instanceof ChestMenu menu)) throw test.assertionException("Ransom chest did not open");
                menu.clicked(trap.getContainerSize() + 27, 0, ContainerInput.QUICK_MOVE, player);
                test.assertTrue(trap.isEmpty() && player.getInventory().getItem(0).isEmpty(),
                        "The deposit must be consumed before the menu click returns");
                test.assertValueEqual(ordinary.getItem(0).getCount(), 20, "Ordinary chests must keep their contents");
            } finally {
                player.closeContainer();
                player.discard();
            }
            test.succeed();
        });
    }

    private RansomChestCheck() {}
}
