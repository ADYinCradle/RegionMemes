package dev.beatjapworld.end;

import com.mojang.serialization.Codec;
import dev.beatjapworld.BeatjapWorld;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.WorldGenRegion;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceType;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.neoforged.neoforge.attachment.AttachmentType;

public final class WharfPiece extends StructurePiece {
    public static final StructurePieceType TYPE = WharfPiece::new;
    public static final AttachmentType<Boolean> APPROVED = AttachmentType.builder(() -> false)
            .serialize(Codec.BOOL.fieldOf("approved")).build();
    private static final Identifier TEMPLATE = Identifier.fromNamespaceAndPath(BeatjapWorld.MOD_ID, "end/island_wharf");
    private final WharfSite site;

    WharfPiece(WharfSite site) {
        super(TYPE, 0, site.bounds());
        this.site = site;
    }

    private WharfPiece(StructurePieceSerializationContext context, CompoundTag tag) {
        super(TYPE, tag);
        site = new WharfSite(tag.read("origin", BlockPos.CODEC).orElseThrow(), tag.read("turn", Rotation.CODEC).orElseThrow());
    }

    @Override
    protected void addAdditionalSaveData(StructurePieceSerializationContext context, CompoundTag tag) {
        tag.store("origin", BlockPos.CODEC, site.origin());
        tag.store("turn", Rotation.CODEC, site.turn());
    }

    @Override
    public void postProcess(WorldGenLevel level, StructureManager manager, ChunkGenerator generator, RandomSource random,
            BoundingBox clip, ChunkPos chunk, BlockPos reference) {
        if (!(level instanceof WorldGenRegion region)) return;
        // All four chunks are in the FEATURES terrain window. Keep the first decision across saves.
        var parts = boundingBox.intersectingChunks().map(q -> region.getChunk(q.x(), q.z())).toList();
        boolean approved = parts.stream().filter(c -> c.hasData(APPROVED)).map(c -> c.getData(APPROVED)).findFirst()
                .orElseGet(() -> parts.stream().noneMatch(c -> c.getPersistedStatus().isOrAfter(ChunkStatus.FEATURES))
                        && site.score(p -> region.getHeight(Heightmap.Types.WORLD_SURFACE, p.getX(), p.getZ()) - 1,
                                p -> region.getBlockState(p).is(Blocks.END_STONE)) >= 0);
        region.getChunk(chunk.x(), chunk.z()).setData(APPROVED, approved);
        if (!approved) return;

        var settings = new StructurePlaceSettings().setRotation(site.turn()).setBoundingBox(clip).setKnownShape(true);
        region.getLevel().getStructureTemplateManager().get(TEMPLATE).orElseThrow()
                .placeInWorld(region, site.origin(), reference, settings, random, Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
    }
}
