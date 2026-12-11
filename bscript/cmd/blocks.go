/*
Copyright © 2026 NAME HERE <EMAIL ADDRESS>
*/
package cmd

import (
	"fmt"
	"text/tabwriter"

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
	RunE: func(cmd *cobra.Command, args []string) error {
		var descriptors []blockstore.BlockDescriptor

		filter, _ := cmd.Flags().GetString("filter")
		noheading, _ := cmd.Flags().GetBool("noheading")

		err := blockstore.OpenDatabase()
		if err != nil {
			return err
		}
		defer blockstore.Cleanup()

		descriptors, err = blockstore.GetDescriptors(filter)
		if err != nil {
			return err
		}

		w := tabwriter.NewWriter(cmd.OutOrStdout(), 1, 1, 3, ' ', 0)
		if !noheading {
			fmt.Fprintln(w, "BLOCK\tTAG\tBLOCK ID\tTYPE\tSTYLE\t")
		}
		for _, b := range descriptors {
			fmt.Fprintf(w, "%s\t%s\t%s\t%s\t%s\n", b.Name, b.Tag, b.Id, b.Type, b.Style)
		}
		w.Flush()

		return nil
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
	blocksCmd.Flags().BoolP("noheading", "n", false, "Do not print column headings")
}
