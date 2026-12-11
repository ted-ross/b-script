/*
Copyright © 2026 NAME HERE <EMAIL ADDRESS>
*/
package cmd

import (
	"log"

	"github.com/spf13/cobra"
	"github.com/ted-ross/bscript/internal/blockstore"
)

// blocksCmd represents the blocks command
var blocksCmd = &cobra.Command{
	Use:   "blocks",
	Short: "List blocks in local storage",
	Long:  `Lists blocks previously pulled to the system or created on the system.`,
	Example: `  bscript blocks --filter type=component
  bscript blocks --filter style=composite`,
	Run: func(cmd *cobra.Command, args []string) {
		var filter string
		filter, _ = cmd.Flags().GetString("filter")
		err := blocksHandler(filter)
		if err != nil {
			log.Fatal(err)
		}
	},
}

func init() {
	rootCmd.AddCommand(blocksCmd)

	// Here you will define your flags and configuration settings.

	// Cobra supports Persistent Flags which will work for this command
	// and all subcommands, e.g.:
	// blocksCmd.PersistentFlags().String("foo", "", "A help for foo")

	// Cobra supports local flags which will only run when this command
	// is called directly, e.g.:
	blocksCmd.Flags().StringP("filter", "f", "", "Filter output based on conditions provided")
}

func blocksHandler(filter string) error {
	var descriptors []blockstore.BlockDescriptor

	err := blockstore.OpenDatabase()
	if err != nil {
		return err
	}
	defer blockstore.Cleanup()

	descriptors, err = blockstore.GetDescriptors(filter)
	if err != nil {
		return err
	}

	return nil
}
